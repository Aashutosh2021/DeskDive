import asyncio
import base64
from io import BytesIO

import httpx
import pytest
from PIL import Image

from serve import chat_inputs, create_app, remote_code


def send(app, method, path, **kwargs):
    async def perform():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(perform())


def url(fmt="PNG"):
    buf = BytesIO()
    Image.new("RGBA", (7, 5), (19, 29, 89, 255)).convert("RGB").save(buf, fmt)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def request(image):
    return {
        "model": "test/model",
        "messages": [
            {"role": "system", "content": "Only JSON."},
            {"role": "user", "content": [
                {"type": "text", "text": "Locate Close"},
                {"type": "image_url", "image_url": {"url": image}},
            ]},
        ],
        "temperature": 0, "stream": False, "response_format": {"type": "json_object"},
    }


def test_openai_messages_and_memory():
    def generate(messages):
        assert messages[0] == {"role": "system", "content": [{"type": "text", "text": "Only JSON."}]}
        text, img = messages[1]["content"]
        assert text == {"type": "text", "text": "Locate Close"}
        assert img["type"] == "image"
        image = img["image"]
        assert image.mode == "RGB" and image.size == (7, 5)
        assert image.getpixel((0, 0)) == (19, 29, 89)
        return '<think>test</think>{"point":[0.1,0.2]}'

    stats = {"allocated_mib": 10, "reserved_mib": 20, "max_allocated_mib": 14}
    app = create_app("test/model", generate, lambda: stats)
    assert send(app, "GET", "/health").json() == {"model": "test/model", **stats}
    answer = send(app, "POST", "/v1/chat/completions", json=request(url()))
    assert answer.status_code == 200
    data = answer.json()
    assert data["choices"][0]["message"] == {
        "role": "assistant", "content": '<think>test</think>{"point":[0.1,0.2]}'
    }
    assert data["usage"]["latency_ms"] > 0


@pytest.mark.parametrize("image", [
    "https://example.invalid/remote", "data:image/png;base64,!", "data:image/png;base64,eA==",
    url("JPEG"), "file:///tmp/example",
])
def test_accepts_only_inline_png(image):
    app = create_app("test/model", lambda _: pytest.fail("called model"), dict)
    response = send(app, "POST", "/v1/chat/completions", json=request(image))
    assert response.status_code == 422
    assert image not in response.text


@pytest.mark.parametrize("change", [
    {"model": "wrong"}, {"stream": True}, {"messages": []},
    {"messages": [{"role": "user", "content": "No screenshot"}]},
    {"messages": [{"role": "user", "content": [{"type": "image_url"}]}]},
])
def test_bad_requests_do_not_run_inference(change):
    app = create_app("test/model", lambda _: pytest.fail("called model"), dict)
    response = send(app, "POST", "/v1/chat/completions", json=request(url()) | change)
    assert response.status_code == 422


def test_native_and_custom_config():
    assert not remote_code({"architectures": ["Qwen3_5ForConditionalGeneration"]})
    assert not remote_code({"auto_map": {}})
    assert remote_code({"auto_map": {"AutoModelForImageTextToText": "custom.Model"}})


def test_disable_thinking_for_compatible_templates():
    class Current:
        def apply_chat_template(self, conversation, **kwargs):
            assert kwargs["enable_thinking"] is False
            assert kwargs["return_dict"] and kwargs["tokenize"] and kwargs["add_generation_prompt"]
            return conversation

    class Older:
        def apply_chat_template(self, conversation, *, return_dict, tokenize, add_generation_prompt, return_tensors):
            assert return_dict and tokenize and add_generation_prompt and return_tensors == "pt"
            return conversation

    for processor in [Current(), Older()]:
        assert chat_inputs(processor, ["unchanged"]) == ["unchanged"]
