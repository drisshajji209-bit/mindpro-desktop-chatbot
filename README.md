# mindpro-desktop-chatbot

# MyAI — Python Desktop AI Assistant

MindPro is a desktop AI Chatbot built with Python and CustomTkinter.
It connects to different AI models through OpenRouter and provides
a graphical interface for interacting with them.

## Features

- Desktop chat interface built with CustomTkinter.
- Multiple AI model options through OpenRouter.
- Model selection from the application.
- Sidebar navigation for New Chat, Search, History, and Account.
- Custom tooltips positioned next to their corresponding buttons.
- Image input and multimodal model integration.
- Audio recording workflow under development.

## AI Models

The current model configuration includes:

- Ling 3.2 Flash
- Nemotron 3.5 Super VL
- Nemotron 3 Nano Omni

Model availability and supported input types depend on the
model and its provider.

## Technologies

- Python
- CustomTkinter
- OpenRouter API
- OpenAI Python SDK
- Pillow
- SoundDevice
- NumPy
- SoundFile

## Installation

1. Clone this repository:

   ```bash
   git clone https://github.com/YOUR_USERNAME/myai-desktop-assistant.git
   ```

2. Open the project folder:

   ```bash
   cd myai-desktop-assistant
   ```

3. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

4. Activate it on Windows:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Create your local `.env` file using `.env.example`
   as a template, then add your own OpenRouter API key.

7. Run the application:

   ```bash
   python chat_ai.py
   ```

## Project Status

MindPro is an ongoing personal development project.

The interface and multi-model integration are being developed
alongside additional multimodal features. Audio functionality
is still under development.

## Screenshots

Add application screenshots to the `screenshots/` directory
and display them here.

## Author

Developed as a personal project to explore Python,
desktop application development, and AI integration.
