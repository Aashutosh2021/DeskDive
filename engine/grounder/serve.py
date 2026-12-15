"""Serve one local vision model on the OpenAI chat completions endpoint."""

import argparse
import base64
import inspect
import logging
from io import BytesIO
from threading import Lock
from time import perf_counter_ns

import uvicorn
from fastapi import FastAPI, HTTPException
from PIL import Image


def remote_code(config):
    return bool(config.get("auto_map"))


def decode_png(url):
    prefix = "data:image/png;base64,"
    if not isinstance(url, str) or not url.startswith(prefix):
        raise ValueError("Expected an inline PNG")
    raw = base64.b64decode(url[len(prefix):], validate=True)
    with Image.open(BytesIO(raw), formats=["PNG"]) as image:
        if image.width * image.height > 8192 * 4320:
            raise ValueError("Image too large")
        return image.convert("RGB")


def conversation(messages):
    result = []
    has_image = False
    for message in messages:
        role = message["role"]
        if role not in ("system", "user", "assistant"):
            raise ValueError("Invalid role")
        parts = message["content"]
        if isinstance(parts, str):
            parts = [{"type": "text", "text": parts}]
        content = []
        for part in parts:
            if part["type"] == "text" and isinstance(part["text"], str):
                content.append({"type": "text", "text": part["text"]})
            elif part["type"] == "image_url":
                image = decode_png(part["image_url"]["url"])
                content.append({"type": "image", "image": image})
                has_image = True
            else:
                raise ValueError("Invalid message content")
        result.append({"role": role, "content": content})
    if not has_image:
        raise ValueError("Missing screenshot")
    return result


def chat_inputs(processor, messages):
    template = processor.apply_chat_template
    params = inspect.signature(template).parameters
    options = {}
    if "enable_thinking" in params or any(p.kind == p.VAR_KEYWORD for p in params.values()):
        options["enable_thinking"] = False
    return template(
        messages, add_generation_prompt=True, tokenize=True,
        return_tensors="pt", return_dict=True, **options,
    )


def create_app(model_id, generate, memory):
    app = FastAPI(title="DeskDive Grounder")
    lock = Lock()

    @app.get("/health")
    def health():
        return {"model": model_id, **memory()}

    @app.post("/v1/chat/completions")
    def complete(request: dict):
        if request.get("model", model_id) != model_id or request.get("stream", False):
            raise HTTPException(422, "Expected the loaded model and a non-streaming request")
        start = perf_counter_ns()
        try:
            messages = conversation(request["messages"])
        except (KeyError, TypeError, ValueError, OSError, Image.DecompressionBombError) as exc:
            raise HTTPException(422, "Expected chat messages with an inline PNG") from exc
        with lock:
            answer = generate(messages)
        elapsed = (perf_counter_ns() - start) / 1_000_000
        return {
            "model": model_id,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}}],
            "usage": {"latency_ms": elapsed},
        }

    return app


def load(model_id, max_new_tokens):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor, PreTrainedConfig

    config, _ = PreTrainedConfig.get_config_dict(model_id)
    options = {"trust_remote_code": remote_code(config), "revision": config.get("_commit_hash")}
    logging.info("Using %s at %s", model_id, options["revision"])
    processor = AutoProcessor.from_pretrained(model_id, **options)
    model = AutoModelForImageTextToText.from_pretrained(
        model_id, dtype=torch.bfloat16, device_map="cuda:0", **options,
    ).eval()

    @torch.inference_mode()
    def generate(messages):
        inputs = chat_inputs(processor, messages).to(device="cuda:0", dtype=torch.bfloat16)
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        new_tokens = output[0, inputs["input_ids"].shape[1]:]
        return processor.decode(new_tokens, skip_special_tokens=True)

    def memory():
        return {
            "allocated_mib": torch.cuda.memory_allocated() / 2**20,
            "reserved_mib": torch.cuda.memory_reserved() / 2**20,
            "max_allocated_mib": torch.cuda.max_memory_allocated() / 2**20,
        }

    return create_app(model_id, generate, memory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1"])
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    args = parser.parse_args()
    if args.max_new_tokens <= 0:
        parser.error("--max-new-tokens must be positive")
    logging.basicConfig(level=logging.INFO)
    app = load(args.model, args.max_new_tokens)
    uvicorn.run(app, host=args.host, port=args.port, ws="none")


if __name__ == "__main__":
    main()
