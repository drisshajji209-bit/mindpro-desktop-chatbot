
import requests
import base64
import mimetypes

from pathlib import Path


class DeciderService:

    def __init__(self, api_key):

        self.api_key = api_key

        self.model = "perplexity/pplx-decider-v1.3:free"

        self.url = "https://openrouter.ai/api/alpha/decisions"

    def analyze(self, question, image_path=None):

        # Prepare input state
        if image_path:

            path = Path(image_path)

            mime_type, _ = mimetypes.guess_type(str(path))

            if mime_type not in (
                "image/png",
                "image/jpeg",
                "image/webp"
            ):
                raise ValueError("Unsupported image format.")

            image_data = base64.b64encode(
                path.read_bytes()
            ).decode("utf-8")

            state = [
                {
                    "type": "text",
                    "text": question
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime_type};base64,{image_data}"
                    }
                }
            ]

        else:
            state = question

        # Request configuration
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,

            "state": state,

            "questions": {
                "answer": {
                    "type": "noul",
                    "instructions": (
                        "Answer the user's question with a "
                        "yes or no judgment."
                    )
                }
            }
        }

        # Send request
        response = requests.post(
            self.url,
            headers=headers,
            json=payload,
            timeout=60
        )

        response.raise_for_status()

        result = response.json()

        answer = result["answers"]["answer"]

        if answer["type"] == "refusal":
            return "The model declined this decision."

        yes_probability = answer["noul"]

        no_probability = 1 - yes_probability

        return (
            f"Yes probability: {yes_probability:.1%}\n"
            f"No probability: {no_probability:.1%}"
        )
