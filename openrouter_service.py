
import base64
import mimetypes

from pathlib import Path
from openai import OpenAI


# Available models
MODELS = {
    "Ling 3.2 Flash":
        "inclusionai/ling-3.2-flash:free",

    "Nemotron 3.5 Super VL":
        "nvidia/nemotron-3.5-super-vl:free",

    "Nemotron 3.5 Nano Omni":
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
}


class OpenRouterService:

    def __init__(self, api_key):

        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key
        )

        self.new_chat()

    def new_chat(self):

        self.messages = [
            {
                "role": "system",
                "content": (
                    "You are MindPro ai, a helpful AI assistant. "
                    "Answer clearly and accurately. "
                    "Analyze uploaded images carefully."
                )
            }
        ]

    def stream_response(
        self,
        message,
        image_path=None,
        audio_bytes=None,
        model_id=None
    ):

        if model_id is not None and model_id not in MODELS.values():
            raise ValueError("Invalid AI model selected.")

        # Prepare user message
        if image_path:

            path = Path(image_path)

            if not path.is_file():
                raise FileNotFoundError("Image not found.")

            if path.stat().st_size > 8 * 1024 * 1024:
                raise ValueError("Image is larger than 8 MB.")

            mime_type, _ = mimetypes.guess_type(str(path))

            if mime_type not in (
                "image/png",
                "image/jpeg",
                "image/webp"
            ):
                raise ValueError("Unsupported image format.")

            image_bytes = path.read_bytes()

            encoded_image = base64.b64encode(
                image_bytes
            ).decode("utf-8")

            image_url = (
                f"data:{mime_type};base64,{encoded_image}"
            )

            user_content = [
                {
                    "type": "text",
                    "text": message or "Analyze this image."
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": image_url
                    }
                }
            ]

        elif audio_bytes:

            encoded_audio = base64.b64encode(
                audio_bytes
            ).decode("utf-8")

            user_content = [
                {
                    "type": "text",
                    "text": message or "Listen to this audio."
                },
                {
                    "type": "input_audio",
                    "input_audio": {
                        "data": encoded_audio,
                        "format": "wav"
                    }
                }
            ]

        else:

            user_content = message

        user_message = {
            "role": "user",
            "content": user_content
        }

        self.messages.append(user_message)

        assistant_response = ""

        try:

           # AUTOMATIC MODEL SELECTION

            if image_path:
                selected_model = MODELS["Nemotron 3.5 Super VL"]

            elif audio_bytes:
                selected_model = MODELS["Nemotron 3.5 Nano Omni"]

            else:
                selected_model = model_id or MODELS["Ling 3.2 Flash"]


            # SEND REQUEST

            stream = self.client.chat.completions.create(
                model=selected_model,
                messages=self.messages,
                stream=True
            )
            

            # Stream response
            for chunk in stream:

                if not chunk.choices:
                    continue

                content = chunk.choices[0].delta.content

                if isinstance(content, str) and content:

                    assistant_response += content

                    yield content

            if not assistant_response:
                raise RuntimeError(
                    "The model returned an empty response."
                )

            # Save assistant response
            self.messages.append({
                "role": "assistant",
                "content": assistant_response
            })

        except Exception:

            if self.messages and self.messages[-1] is user_message:
                self.messages.pop()

            raise

    def close(self):

        self.client.close()