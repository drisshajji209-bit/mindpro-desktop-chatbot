
from google import genai


class GeminiService:

    def __init__(self, api_key):

        self.client = genai.Client(
            api_key=api_key
        )

        self.model = "gemini-4-hydrogen"

        self.new_chat()

    def new_chat(self):
        """Start a new conversation."""

        self.chat = self.client.chats.create(
            model=self.model
        )

    def stream_response(self, message):
        """Generate a response progressively."""

        for chunk in self.chat.send_message_stream(message):

            if chunk.text:
                yield chunk.text

    def close(self):
        """Close the Gemini client."""

        self.client.close()
