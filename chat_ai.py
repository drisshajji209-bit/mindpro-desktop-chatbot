import os
import threading
import queue
from openrouter_service import OpenRouterService, MODELS
import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path
from PIL import Image
from audio_recorder import AudioRecorder

import io
import sounddevice as sd
import soundfile as sf
import time 
import numpy as np
import tkinter as tk

# ---------------- CONFIGURATION ----------------


API_KEY = "YOUR_OPENROUTER_API_KEY"  # Keep private; do not upload this file with a real key.

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ToolTip:
    def __init__(self, widget, text, delay=500, position="top"):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.position = position
        self.after_id = None
        self.tip_window = None

        self.widget.bind("<Enter>", self._schedule, add="+")
        self.widget.bind("<Leave>", self._hide, add="+")
        self.widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._cancel()
        self.after_id = self.widget.after(
            self.delay, self._show
        )

    def _show(self):
        self.after_id = None

        if self.tip_window is not None:
            return

        if not self.widget.winfo_exists():
            return

        self.tip_window = ctk.CTkToplevel(self.widget)
        self.tip_window.withdraw()
        self.tip_window.overrideredirect(True)
        self.tip_window.attributes("-topmost", True)


        label = ctk.CTkLabel(
            self.tip_window,
            text=self.text,
            bg_color="transparent",
            fg_color="#323F53",
            text_color="white",
            border_width=1,
            border_color="#003EC3",
            corner_radius=30,
            padx=13,
            pady=10,
            font=ctk.CTkFont(size=12)
        )

        label.pack(padx=1, pady=1, anchor="center")

        self.tip_window.update_idletasks()

        # Get the button's position
        button_x = self.widget.winfo_rootx()
        button_y = self.widget.winfo_rooty()

        # Get the button's dimensions
        button_width = self.widget.winfo_width()
        button_height = self.widget.winfo_height()

        # Get the tooltip's dimensions
        tip_width = self.tip_window.winfo_width()
        tip_height = self.tip_window.winfo_height()

        # Position the tooltip to the right of the button
        x = button_x + button_width + 8

        # Center the tooltip vertically with the button
        y = button_y + button_height // 2 - tip_height // 2

        self.tip_window.geometry(f"+{x}+{y}")

        self.tip_window.deiconify()
        self.tip_window.lift()
        if self.position == "right":

            # Position the tooltip on the right side
            x = (
                self.widget.winfo_rootx()
                + self.widget.winfo_width()
                + 8
            )

            # Center it vertically with the button
            y = (
                self.widget.winfo_rooty()
                + self.widget.winfo_height() // 2
                - self.tip_window.winfo_height() // 2
            )

        else:

            # Default position: above the button
            x = (
                self.widget.winfo_rootx()
                + self.widget.winfo_width() // 2
                - self.tip_window.winfo_width() // 2
            )

            y = (
                self.widget.winfo_rooty()
                - self.tip_window.winfo_height()
                - 8
            )

            if y < 5:
                y = (
                    self.widget.winfo_rooty()
                    + self.widget.winfo_height()
                    + 8
                )

        self.tip_window.geometry(
            f"+{max(5, x)}+{max(5, y)}"
        )

        self.tip_window.deiconify()

    def _cancel(self):
        if self.after_id is not None:
            self.widget.after_cancel(self.after_id)
            self.after_id = None

    def _hide(self, event=None):
        self._cancel()

        if self.tip_window is not None:
            self.tip_window.destroy()
            self.tip_window = None

# ---------------- MAIN APPLICATION ----------------

class MyAI(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("MindPro - AI Assistant")
        self.geometry("1100x750")
        self.minsize(800, 550)

        self.configure(fg_color="#000000")

        #---------------- AUDIO RECORDER ----------------
        self.recorder = AudioRecorder()
        self.is_recording = False

        self.is_audio_playing = False

        self.selected_audio_bytes = None
        self.audio_duration = 0

        self.selected_folder = None

        # Image preview
        self.selected_image = None
        self.preview_ctk_image = None

        # Selected file
        self.selected_file = None
        # OpenRouter service
        self.ai = OpenRouterService(API_KEY)

        # Background communication
        self.response_queue = queue.Queue()

        self.is_busy = False
        self.current_response = ""
        self.assistant_label = None
        self._scroll_job = None

        self.build_ui()

        self.after(50, self.process_queue)

        self.protocol("WM_DELETE_WINDOW", self.close_app)

    # ---------------- INTERFACE ----------------

    def build_ui(self):

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
       




        # ---------------- SIDEBAR ----------------

        self.sidebar_expanded = True

        # Create the sidebar BEFORE creating widgets that use it.
        self.sidebar = ctk.CTkFrame(
            self,
            width=200,
            corner_radius=25,
            border_width=1,
            border_color="#003EC3",
            fg_color="#111827"
        )

        self.sidebar.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(4, weight=1)

        # Icon-only navigation shown when the sidebar is collapsed.
        self.collapsed_nav = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )
        self.collapsed_nav.grid(
            row=1,
            column=0,
            rowspan=4,
            sticky="nsew",
            padx=8,
            pady=8
        )
        self.collapsed_nav.grid_columnconfigure(0, weight=1)
        self.collapsed_nav.grid_remove()

        # TOP SECTION

        self.sidebar_top = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent"
        )

        self.sidebar_top.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=12,
            pady=(18, 25)
        )

        self.sidebar_icon = ctk.CTkImage(
    light_image=Image.open("assets/panel-left.png"),
    dark_image=Image.open("assets/panel-left.png"),
    size=(20, 20)
    )
        
        self.sidebar_icon_expanded = ctk.CTkImage(
    light_image=Image.open("assets/graph-star.png"),
    dark_image=Image.open("assets/graph-star.png"),
    size=(20, 20)
    )
        
        #sidebar icons

        self.search_icon = ctk.CTkImage(
            light_image=Image.open("assets/search.png"),
            dark_image=Image.open("assets/search.png"),
            size=(20, 20)
        )

        self.chat_history_icon = ctk.CTkImage(
            light_image=Image.open("assets/chat.png"),
            dark_image=Image.open("assets/chat.png"),
            size=(20, 20)
        )

        self.account_icon = ctk.CTkImage(
            light_image=Image.open("assets/account-icon.png"),
            dark_image=Image.open("assets/account-icon.png"),
            size=(20, 20)
        )
        
        self.toggle_button = ctk.CTkButton(
            self.sidebar_top,
            image=self.sidebar_icon,
            text="",
            width=25,
            height=25,
            font=("Arial", 20),
            fg_color="transparent",
            hover_color="#334155",
            command=self.toggle_sidebar
        )

        self.toggle_button.pack(side="left")

        self.sidebar_logo = ctk.CTkLabel(
            self.sidebar_top,
            text="MindPro",
            font=("Arial", 20, "bold"),
            text_color="#FFFFFF"
        )

        self.sidebar_logo.pack(
            side="left",
            padx=12
        )

        # NEW CHAT

        self.new_chat_button = ctk.CTkButton(
            self.sidebar,
            text="+  New Chat",
            height=35,
            corner_radius=30,
            fg_color="#003EC3",
            hover_color="#002DA0",
            command=self.new_chat
        )

        self.new_chat_button.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=12,
            pady=(0, 12)
        )
        ToolTip(self.new_chat_button, "New chat", position="right")

        # SEARCH

        self.search_entry = ctk.CTkEntry(
            self.sidebar,
            placeholder_text="⌕  Search chats",
            height=35,
            corner_radius=30,
            border_width=1,
            border_color="#003EC3",
            fg_color="#1E293B",
        )

        self.search_entry.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=12,
            pady=5
        )

        # New Chat button for collapsed sidebar
        self.rail_new_chat_button = ctk.CTkButton(
            self.collapsed_nav,
            text="+",
            width=35,
            height=35,
            corner_radius=30,
            font=("Arial", 21, "bold"),
            fg_color="#003EC3",
            hover_color="#002DA0",
            command=self.new_chat
        )
        self.rail_new_chat_button.pack(side="top", pady=(4, 8))
        ToolTip(self.rail_new_chat_button, "New chat", position="right")


        # Search button for collapsed sidebar
        self.search_button = ctk.CTkButton(
                    self.collapsed_nav,
                    text="",
                    image=self.search_icon,
                    width=35,
                    height=35,
                    corner_radius=30,
                    fg_color="#334155",
                    hover_color="#475569",
                    command=self.focus_sidebar_search
                )
        self.search_button.pack(side="top", pady=(12, 6))
        ToolTip(self.search_button, "Search chats", position="right")


        # HISTORY TITLE

        self.history_title = ctk.CTkLabel(
            self.sidebar,
            text="Recent",
            font=("Arial", 12, "bold"),
            text_color="#94A3B8"
        )

        self.history_title.grid(
            row=3,
            column=0,
            sticky="w",
            padx=18,
            pady=(20, 10)
        )

        # CONVERSATION HISTORY

        self.chat_history_frame = ctk.CTkScrollableFrame(
            self.sidebar,
            fg_color="transparent",
            corner_radius=0
        )

        self.chat_history_frame.grid(
            row=4,
            column=0,
            sticky="nsew",
            padx=8,
            pady=5
        )

        self.empty_history_label = ctk.CTkLabel(
            self.chat_history_frame,
            text="Your conversations\nwill appear here.",
            text_color="#64748B",
            font=("Arial", 12),
            justify="left"
        )

        self.empty_history_label.pack(
            anchor="w",
            padx=10,
            pady=10
        )

        # History button for collapsed sidebar

        self.history_button = ctk.CTkButton(
            self.collapsed_nav,
            text="",
            image=self.chat_history_icon,
            width=35,
            height=35,
            corner_radius=30,
            fg_color="#334155",
            hover_color="#475569",
            command=self.expand_sidebar
        )
        self.history_button.pack(side="top", pady=6)
        ToolTip(self.history_button, "Chat history", position="right")

        # BOTTOM ACCOUNT SECTION

        self.profile_frame = ctk.CTkFrame(
            self.sidebar,
            fg_color="#1E293B",
            corner_radius=30
        )

        self.profile_frame.grid(
            row=5,
            column=0,
            sticky="ew",
            padx=12,
            pady=15
        )

        self.profile_label = ctk.CTkLabel(
            self.profile_frame,

            text="My Account",
            font=("Arial", 13, "bold"),
            text_color="#FFFFFF",
            corner_radius=30,
            fg_color="#1E293B",
        )

        self.profile_label.pack(
            padx=12,
            pady=14,
            side="left"
        )

        # Profile icon for collapsed sidebar
        self.rail_profile_button = ctk.CTkButton(
            self.sidebar,
            text="",
            image=self.account_icon,
            width=30,
            height=30,
            corner_radius=30,
            fg_color="transparent",
            hover_color="#263449",
            command=self.expand_sidebar
        )
        self.rail_profile_button.grid(
            row=5,
            column=0,
            padx=12,
            pady=15,

        )
        self.rail_profile_button.grid_remove()
        ToolTip(self.rail_profile_button, "My account", position="right")

        

        # MAIN CHAT

        self.main_area = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color="#000000"
        )

        self.main_area.grid(
            row=0,
            column=1,
            sticky="nsew"
        )

        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        # HEADER

        self.header = ctk.CTkFrame(
            self.main_area,
            height=65,
            corner_radius=30,
            fg_color="#000000"
        )

        self.header.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=30
        )

        self.header.grid_propagate(False)

        self.header_title = ctk.CTkLabel(
            self.header,
            text="New Chat",
            font=("Arial", 18, "bold"),
            text_color="#FFFFFF"
        )

        self.header_title.pack(
            side="left",
            pady=20
        )

        # MESSAGE AREA

        self.chat_frame = ctk.CTkScrollableFrame(
            self.main_area,
            fg_color="transparent",
            corner_radius=0
        )

        self.chat_frame.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=30,
            pady=10
        )

        self.chat_frame._parent_canvas.bind(
            "<MouseWheel>",
            self.cancel_pending_scroll,
            add="+"
        )

        self.show_welcome()


# ---------------- INPUT AREA ----------------

    
        self.input_area = ctk.CTkFrame(
            self.main_area,
            fg_color="#0B0F19",
            corner_radius=0
        )

        self.input_area.grid(
            row=2,
            column=0,
            sticky="ew",
            padx=30,
            pady=20
        )

        # Main rounded composer container
        self.composer = ctk.CTkFrame(
            self.input_area,
            fg_color="#1E293B",
            corner_radius=30,
            border_width=1,
            border_color="#003EC3"
        )

        self.composer.pack(fill="x")


        # ---------------- LIVE RECORDING PREVIEW ----------------

        self.recording_frame = ctk.CTkFrame(
            self.composer,
            fg_color="#31445F",
            corner_radius=30,
            border_width=1,
            border_color="#003EC3"
        )

        # Recording information
        self.recording_info = ctk.CTkFrame(
            self.recording_frame,
            fg_color="transparent"
        )

        self.recording_info.pack(
            fill="x",
            padx=12,
            pady=(8, 0)
        )

        # Red recording indicator
        self.recording_dot = ctk.CTkLabel(
            self.recording_info,
            text="●",
            text_color="#EF4444",
            font=("Arial", 13)
        )

        self.recording_dot.pack(side="left")

        # Recording label
        self.recording_label = ctk.CTkLabel(
            self.recording_info,
            text="Recording",
            text_color="#FFFFFF",
            font=("Arial", 12, "bold")
        )

        self.recording_label.pack(
            side="left",
            padx=6
        )

        # Recording timer
        self.recording_timer = ctk.CTkLabel(
            self.recording_info,
            text="00:00",
            text_color="#94A3B8",
            font=("Arial", 12)
        )

        self.recording_timer.pack(side="right")

        # Live waveform canvas
        self.waveform_canvas = tk.Canvas(
            self.recording_frame,
            height=40,
            bg="#31445F",
            highlightthickness=0,
            bd=0,
        )

        self.waveform_canvas.pack(
            fill="x",
            padx=12,
            pady=8
        )

        # Initially hidden
        self.recording_frame.pack_forget()

        # Recording timer variables
        self.recording_started_at = None
        self.recording_ui_job = None

        # Recorded audio preview
        self.audio_preview_frame = ctk.CTkFrame(
            self.composer,
            fg_color="#31445F",
            corner_radius=30,
            border_width=1,
            border_color="#003EC3"
        )

        self.audio_preview_label = ctk.CTkLabel(
            self.audio_preview_frame,
            text="",
            font=("Arial", 12),
            text_color="#FFFFFF",
            border_width=1,
            border_color="#003EC3",
        )
        self.audio_preview_label.pack(
            side="left",
            padx=10,
            pady=8
        )

        self.remove_audio_button = ctk.CTkButton(
            self.audio_preview_frame,
            text="×",
            width=30,
            height=30,
            fg_color="transparent",
            hover_color="#334155",
            command=self.remove_audio
        )
        self.remove_audio_button.pack(
            side="right",
            padx=8
        )
        self.audio_preview_frame.pack_forget()


        # IMAGE PREVIEW AREA

        self.attachment_preview = ctk.CTkFrame(
            self.composer,
            fg_color="transparent"
        )

        self.preview_image_label = ctk.CTkLabel(
            self.attachment_preview,
            text="",
            border_width=1,
            border_color="#334155",
        )

        self.preview_image_label.pack(
            side="left",
            padx=(10, 8),
            pady=8
        )

        self.file_label = ctk.CTkLabel(
            self.attachment_preview,
            text="",
            font=("Arial", 12),
            text_color="#CBD5E1"
        )

        self.file_label.pack(
            side="left",
            padx=5
        )


        self.remove_image_button = ctk.CTkButton(
            self.attachment_preview,
            text="×",
            width=30,
            height=30,
            fg_color="transparent",
            hover_color="#334155",
            command=self.remove_image
        )

        self.remove_image_button.pack(
            side="right",
            padx=8
        )

        # Hide the preview until an image is selected
        self.attachment_preview.pack_forget()


        # FOLDER ATTACHMENT PREVIEW

        self.folder_preview = ctk.CTkFrame(
            self.composer,
            fg_color="#263449",
            corner_radius=10
        )

        self.folder_icon = ctk.CTkLabel(
            self.folder_preview,
            text="🗀",
            font=("Arial", 20)
        )

        self.folder_icon.pack(
            side="left",
            padx=10,
            pady=8
        )

        self.folder_label = ctk.CTkLabel(
            self.folder_preview,
            text="",
            font=("Arial", 12),
            text_color="#FFFFFF"
        )

        self.folder_label.pack(
            side="left",
            padx=5
        )

        self.remove_folder_button = ctk.CTkButton(
            self.folder_preview,
            text="×",
            width=30,
            height=30,
            fg_color="transparent",
            hover_color="#334155",
            command=self.remove_folder
        )

        self.remove_folder_button.pack(
            side="right",
            padx=8
        )

        self.folder_preview.pack_forget()


        # Message textbox
        self.message_input = ctk.CTkTextbox(
            self.composer,
            height=50,
            corner_radius=30,
            fg_color="transparent",
            text_color="#FFFFFF",
            font=("Arial", 14),
            wrap="word"
        )

        self.message_input.pack(
            fill="x",
            padx=15,
            pady=(10, 5)
        )


        # Bottom toolbar
        self.toolbar = ctk.CTkFrame(
            self.composer,
            fg_color="transparent"
        )

        self.toolbar.pack(
            fill="x",
            padx=12,
            pady=(2, 10)
        )

        self.model_selector = ctk.CTkOptionMenu(
        self.toolbar,

        values=list(MODELS.keys()),

        width=100,
        height=30,

        fg_color="#1E293B",
        button_color="#334155",
        button_hover_color="#475569",
        dropdown_fg_color="#1E293B",
        dropdown_hover_color="#334155",
        corner_radius=15,

        font=("Arial", 12),

    )

        self.model_selector.set(list(MODELS.keys())[0])

        self.model_selector.pack(
            side="left",
            padx=10
        )

        #---------------- MICROPHONE BUTTON ----------------
        self.mic_icon = ctk.CTkImage(
                light_image=Image.open("assets/mic.png"),
                dark_image=Image.open("assets/mic.png"),
                size=(20, 20)
            )
        self.mic_pause = ctk.CTkImage(
                       light_image=Image.open("assets/mic-pause.png"),
                       dark_image=Image.open("assets/mic-pause.png"),
                       size=(20, 20)
                   )
        self.mic_stop = ctk.CTkImage(
                       light_image=Image.open("assets/mic-off.png"),
                       dark_image=Image.open("assets/mic-off.png"),
                       size=(20, 20)
                   )
        
        self.mic_button = ctk.CTkButton(
                        self.toolbar,
                        image=self.mic_icon,
                        text="",
                        width=38,
                        height=35,
                        corner_radius=30,
                        border_width=0,
                        font=("Arial", 17),
                        fg_color="#334155",
                        hover_color="#475569",
                        command=self.toggle_recording
                    )
        
        self.mic_button.pack(
                    side="right",
                    padx=5
                )
        ToolTip(self.mic_button, "Dictate", position="top")

        
        # Attachment button
        self.attach_button = ctk.CTkButton(
            self.toolbar,
            text="+",
            width=35,
            height=35,
            corner_radius=30,
            font=("Arial", 22),
            fg_color="#334155",
            hover_color="#475569",
            command=self.toggle_attachment_popup,
        )

        self.attach_button.pack(
            side="left",
            padx=(0, 10)
        )

        ToolTip(self.attach_button, "Attach files", position="top")

        # Selected file name
        self.file_label2 = ctk.CTkLabel(
            self.toolbar,
            text="",
            font=("Arial", 11),
            text_color="#94A3B8"
        )

        self.file_label2.pack(
            side="left"
        )

        # Model indicator
        self.model_label = ctk.CTkLabel(
            self.toolbar,
            text="",
            font=("Arial", 12, "bold"),
            text_color="#94A3B8"
        )

        self.model_label.pack(
            side="left",
            padx=10
        )

        if self.model_selector.get() == "Ling 3.2 Flash":
            self.model_label.configure(
                text="Ling 3.2 Flash"
            )

        elif self.model_selector.get() == "Nemotron 3.5 Super VL":
            self.model_label.configure(
                text="Nemotron 3.5 Super VL"
            )
        else:
            self.model_label.configure(
                text="Unknown Model"
            )

        self.thinking_icon = ctk.CTkImage(
            light_image=Image.open("assets/thinking.png"),
            dark_image=Image.open("assets/thinking.png"),
            size=(20, 20)
        )

        #thinking button
        self.thinking_button = ctk.CTkButton(
            self.toolbar,
            image=self.thinking_icon,
            text="",
            width=35,
            height=35,
            corner_radius=30,
            font=("Arial", 17),
            fg_color="#334155",
            hover_color="#0148AC"
        )
        self.thinking_button.pack(
            side="right",
            padx=5
        )

        ToolTip(self.thinking_button, "Thinking...", position="top")

        # Send button
        self.send_button = ctk.CTkButton(
            self.toolbar,
            text="↑",
            width=38,
            height=35,
            corner_radius=30,
            font=("Arial", 20, "bold"),
            fg_color="#003EC3",
            hover_color="#002DA0",
            command=self.send_message
        )

        self.send_button.pack(
            side="right"
        )

        ToolTip(self.send_button, "Send message", position="top")


        # Enter sends, Shift + Enter creates a new line
        self.message_input.bind(
            "<Return>",
            self.handle_enter
        )

    
    


    def toggle_sidebar(self):

        if self.sidebar_expanded:

            # COLLAPSE SIDEBAR
            self.sidebar.configure(width=70)

            self.sidebar_logo.pack_forget()

            self.new_chat_button.grid_remove()
            self.search_entry.grid_remove()
            self.history_title.grid_remove()
            self.chat_history_frame.grid_remove()
            self.profile_frame.grid_remove()

            # Show icon-only navigation and profile shortcut.
            self.collapsed_nav.grid()
            self.rail_profile_button.grid()

            self.sidebar_expanded = False

        else:

            # EXPAND SIDEBAR
            self.sidebar.configure(width=200)

            self.collapsed_nav.grid_remove()
            self.rail_profile_button.grid_remove()

            self.sidebar_logo.pack(
                side="left",
                padx=12
            )

            self.new_chat_button.grid()
            self.search_entry.grid()
            self.history_title.grid()
            self.chat_history_frame.grid()
            self.profile_frame.grid()

            self.sidebar_expanded = True

    def expand_sidebar(self):

        if not self.sidebar_expanded:
            self.toggle_sidebar()

    def focus_sidebar_search(self):

        self.expand_sidebar()

        self.after(100, self.search_entry.focus_set)

    def toggle_recording(self):

        if self.is_busy:
            return

        # ==========================
        # START RECORDING
        # ==========================

        if not self.is_recording:

            try:

                self.recorder.start_recording()

                self.remove_audio()
                self.is_recording = True

                self.recording_started_at = time.perf_counter()

                # Show recording interface
                self.recording_frame.pack(
                    fill="x",
                    padx=12,
                    pady=(8, 5),
                    before=self.message_input
                )

                self.recording_timer.configure(
                    text="00:00"
                )

                self.waveform_canvas.delete("all")

                # Update microphone button
                self.mic_button.configure(
                    image=self.mic_stop,
                    fg_color="#DC2626",
                    hover_color="#B91C1C"
                )

                self.header_title.configure(
                    text="Recording..."
                )

                # Start live animation
                self.update_live_recording()

            except Exception as error:

                self.add_message(
                    "Microphone error: " + str(error),
                    is_user=False
                )

            return

        # ==========================
        # STOP RECORDING
        # ==========================

        try:

            # Stop visualizer updates
            if self.recording_ui_job is not None:

                self.after_cancel(
                    self.recording_ui_job
                )

                self.recording_ui_job = None

            # Stop microphone and save recording
            audio_bytes = self.recorder.stop_recording()

            self.is_recording = False

            self.selected_audio_bytes = audio_bytes

            # Calculate recording duration
            self.audio_duration = (
                time.perf_counter() - self.recording_started_at
            )

            minutes = int(self.audio_duration // 60)
            seconds = int(self.audio_duration % 60)

            # Hide live recording interface
            self.recording_frame.pack_forget()

            # Show final audio preview
            self.audio_preview_label.configure(
                text=f"Voice message • {minutes:02d}:{seconds:02d}"
            )

            self.audio_preview_frame.pack(
                fill="x",
                padx=12,
                pady=(8, 0),
                before=self.message_input
            )

            # Restore microphone appearance
            self.mic_button.configure(
                image=self.mic_icon,
                fg_color="#334155",
                hover_color="#475569"
            )

            self.header_title.configure(
                text="Conversation"
            )

        except Exception as error:

            self.is_recording = False

            self.recording_frame.pack_forget()

            self.mic_button.configure(
                image=self.mic_icon,
                text="",
                fg_color="#334155",
                hover_color="#475569"
            )

            self.header_title.configure(
                text="Conversation"
            )

            self.add_message(
                "Recording error: " + str(error),
                is_user=False
            )

    
    def update_live_recording(self):

        if not self.is_recording:
            return

        # Update elapsed time
        elapsed = int(
            time.perf_counter() - self.recording_started_at
        )

        minutes = elapsed // 60
        seconds = elapsed % 60

        self.recording_timer.configure(
            text=f"{minutes:02d}:{seconds:02d}"
        )

        # Get current microphone levels
        levels = self.recorder.get_audio_levels()

        canvas = self.waveform_canvas

        canvas.delete("waveform")

        width = max(canvas.winfo_width(), 100)
        height = canvas.winfo_height()

        center = height // 2

        # Draw waveform
        bar_count = max(1, width // 8)

        # Align levels to the right
        levels = levels[-bar_count:]

        if not levels:
            levels = [0.02]

        available_width = width - 10

        for i, level in enumerate(levels):

            x = (
                width - len(levels) * 8
                + i * 8
                + 4
            )

            bar_height = max(
                3,
                int(level * 35)
            )

            canvas.create_line(
                x,
                center - bar_height / 2,
                x,
                center + bar_height / 2,
                fill="#60A5FA",
                width=3,
                capstyle=tk.ROUND,
                tags="waveform"
            )

        # Schedule next refresh
        self.recording_ui_job = self.after(
            50,
            self.update_live_recording
        )





    # ---------------- WELCOME SCREEN ----------------

    def show_welcome(self):

        self.welcome = ctk.CTkFrame(
            self.chat_frame,
            fg_color="transparent"
        )

        self.welcome.pack(
            expand=True,
            pady=150
        )

        ctk.CTkLabel(
            self.welcome,
            text="How can I help you today?",
            font=("Arial", 27, "bold"),
            text_color="#FFFFFF"
        ).pack(pady=10)

        ctk.CTkLabel(
            self.welcome,
            text="Ask me anything.",
            font=("Arial", 14),
            text_color="#94A3B8"
        ).pack()

        # ---------------- ATTACH FILE ----------------

    def toggle_attachment_popup(self):

        # Close popup if it is already open
        if hasattr(self, "attachment_popup"):

            if self.attachment_popup.winfo_exists():
                self.attachment_popup.destroy()
                return

        # Create popup window
        self.attachment_popup = ctk.CTkToplevel(self)

        self.attachment_popup.overrideredirect(True)
        self.attachment_popup.attributes("-topmost", True)

        # Popup appearance
        popup_frame = ctk.CTkFrame(
            self.attachment_popup,
            width=210,
            corner_radius=20,
            fg_color="transparent",
            border_width=1,
            border_color="#334155"
        )

        popup_frame.pack(fill="both", expand=True)

        upload_image_icon = ctk.CTkImage(
            light_image=Image.open("assets/image.png"),
            dark_image=Image.open("assets/image.png"),
            size=(20, 20)
        )
        upload_file_icon = ctk.CTkImage(
            light_image=Image.open("assets/file.png"),
            dark_image=Image.open("assets/file.png"),
            size=(20, 20)
        )
        select_folder_icon = ctk.CTkImage(
            light_image=Image.open("assets/folder.png"),
            dark_image=Image.open("assets/folder.png"),
            size=(20, 20)
        )
        
        # Upload image button
        ctk.CTkButton(
            popup_frame,
            text="Import Image",
            image=upload_image_icon,
            anchor="w",
            height=32,
            fg_color="transparent",
            hover_color="#334155",
            command=lambda: self.popup_action(self.attach_image)
        ).pack(fill="x", padx=8, pady=(5, 2))


        # Upload file button
        ctk.CTkButton(
            popup_frame,
            text="Import File",
            image=upload_file_icon,
            anchor="w",
            height=32,
            fg_color="transparent",
            hover_color="#334155",
            command=lambda: self.popup_action(self.attach_file)
        ).pack(fill="x", padx=8, pady=2)

        #Folder selection button
        ctk.CTkButton(
            popup_frame,
            text="Select Folder",
            image=select_folder_icon,
            anchor="w",
            height=32,
            fg_color="transparent",
            hover_color="#334155",
            command=lambda: self.popup_action(self.attach_folder)
        ).pack(fill="x", padx=8, pady=2)

        # Close button
        ctk.CTkButton(
            popup_frame,
            text="✕  Close",
            anchor="w",
            height=32,
            fg_color="transparent",
            hover_color="#334155",
            command=self.close_attachment_popup
        ).pack(fill="x", padx=8, pady=(2, 5))

        # Size and position the popup from its contents so every option fits.
        self.attachment_popup.update_idletasks()
        popup_width = popup_frame.winfo_reqwidth()
        popup_height = popup_frame.winfo_reqheight()

        x = self.attach_button.winfo_rootx()
        button_y = self.attach_button.winfo_rooty()
        y = button_y - popup_height - 8
        if y < 0:
            y = button_y + self.attach_button.winfo_height() + 8

        x = max(0, min(x, self.winfo_screenwidth() - popup_width))
        y = max(0, min(y, self.winfo_screenheight() - popup_height))
        self.attachment_popup.geometry(
            f"{popup_width}x{popup_height}+{x}+{y}"
        )


    def popup_action(self, function):

        self.close_attachment_popup()
        function()


    def close_attachment_popup(self):

        if hasattr(self, "attachment_popup"):

            if self.attachment_popup.winfo_exists():
                self.attachment_popup.destroy()

    def attach_file(self):

        file_path = filedialog.askopenfilename(
            title="Select a file",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.webp"),
                ("Documents", "*.pdf *.txt *.md"),
                ("All files", "*.*")
            ]
        )
    
    def attach_folder(self):

        folder_path = filedialog.askdirectory(
            title="Select a folder"
        )

        if not folder_path:
            return

        self.selected_folder = Path(folder_path)

        # Count files inside the selected folder
        files = [
            file for file in self.selected_folder.rglob("*")
            if file.is_file()
        ]

        self.folder_label.configure(
            text=f"{self.selected_folder.name}  •  {len(files)} files"
        )

        self.folder_preview.pack(
            fill="x",
            padx=12,
            pady=(8, 0),
            before=self.message_input
        )


    def remove_folder(self):

        self.selected_folder = None

        self.folder_label.configure(text="")

        self.folder_preview.pack_forget()


    
    def attach_image(self):

        file_path = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.webp")
            ]
        )

        if not file_path:
            return

        try:

            # Open image
            with Image.open(file_path) as image:

                # Create a small preview
                image.thumbnail((65, 65))
                preview = image.copy()

            self.selected_image = file_path

            # Create CustomTkinter image
            self.preview_ctk_image = ctk.CTkImage(
                light_image=preview,
                dark_image=preview,
                size=preview.size
            )

            # Display preview
            self.preview_image_label.configure(
                image=self.preview_ctk_image
            )

            self.file_label.configure(
                text=Path(file_path).name
            )

            # Show attachment area
            self.attachment_preview.pack(
                fill="x",
                padx=12,
                pady=(8, 0),
                before=self.message_input
            )

        except Exception as error:

            messagebox.showerror(
                "Image Error",
                str(error)
            )


    def remove_image(self):

        self.selected_image = None
        self.preview_ctk_image = None

        self.preview_image_label.configure(
            image=None
        )

        self.file_label.configure(
            text=""
        )

        self.attachment_preview.pack_forget()

    def remove_audio(self):

        self.selected_audio_bytes = None
        self.audio_preview_label.configure(text="")
        self.audio_preview_frame.pack_forget()


    # ---------------- MESSAGE BUBBLES ----------------


    def add_message(self, text, is_user=False, image_path=None):

        row = ctk.CTkFrame(
            self.chat_frame,
            fg_color="transparent"
        )

        row.pack(
            fill="x",
            pady=8,
            padx=10
        )

        color = "#334155" if is_user else "#003EC3"

        bubble = ctk.CTkFrame(
            row,
            fg_color=color,
            corner_radius=30,
            border_width=1,
            border_color="#334155"
        )

        bubble.pack(
            anchor="e" if is_user else "w",
            padx=5
        )

        # Display attached image
        if image_path:

            with Image.open(image_path) as original:

                original.thumbnail((380, 260))

                preview = original.copy()

            photo = ctk.CTkImage(
                light_image=preview,
                dark_image=preview,
                size=preview.size
            )

            image_label = ctk.CTkLabel(
                bubble,
                text="",
                image=photo
            )

            image_label.pack(
                padx=12,
                pady=10
            )

            # Keep image reference alive
            image_label.image = photo

        # Display message text after an attached image.
        message_label = None

        if text:

            message_label = ctk.CTkLabel(
                bubble,
                text=text,
                text_color="#FFFFFF",
                font=("Arial", 14),
                justify="left",
                anchor="w",
                wraplength=650
            )

            message_label.pack(
                padx=16,
                pady=12
            )

        self.scroll_to_bottom(force=is_user)

        return message_label if message_label is not None else bubble


    # ---------------- SCROLLING ----------------

    def cancel_pending_scroll(self, event=None):

        if self._scroll_job is not None:
            self.after_cancel(self._scroll_job)
            self._scroll_job = None

    def scroll_to_bottom(self, force=False):

        canvas = self.chat_frame._parent_canvas

        if not force and canvas.yview()[1] < 0.99:
            return

        if self._scroll_job is None:
            self._scroll_job = self.after_idle(
                self._finish_scroll_to_bottom
            )

    def _finish_scroll_to_bottom(self):

        self._scroll_job = None
        self.chat_frame._parent_canvas.yview_moveto(1.0)

    # ---------------- SEND MESSAGE ----------------

    def handle_enter(self, event):

        # Shift + Enter creates a new line
        if event.state & 0x0001:
            return None

        self.send_message()

        return "break"

    def send_message(self):

        if self.is_busy:
            return

        message = self.message_input.get(
            "1.0",
            "end-1c"
        ).strip()

        image_path = self.selected_image
        audio_bytes = self.selected_audio_bytes

        if (
            not message
            and not image_path
            and not audio_bytes
            and not self.selected_folder
        ):
            return

        # Attach folder contents as a listing
        if self.selected_folder:

            folder = Path(self.selected_folder)
            files = [
                p for p in folder.rglob("*")
                if p.is_file()
            ]
            listing = "\n".join(
                str(p.relative_to(folder))
                for p in files[:50]
            )
            extra = (
                f"[Folder attached: {folder.name} "
                f"({len(files)} files)]\n{listing}"
            )
            message = (message + "\n" + extra) if message else extra

        if self.welcome.winfo_exists():
            self.welcome.destroy()

        self.header_title.configure(
            text="Conversation"
        )

        # Display user's text and image
        self.add_message(
            message or (
                self.audio_preview_label.cget("text")
                if audio_bytes else ""
            ),
            is_user=True,
            image_path=image_path
        )

        # Clear input and attachment preview
        self.message_input.delete("1.0", "end")

        if image_path:
            self.remove_image()

        if audio_bytes:
            self.remove_audio()

        self.remove_folder()

        # Show loading message
        self.current_response = ""

        self.assistant_label = self.add_message(
            "Thinking...",
            is_user=False
        )

        self.is_busy = True

        self.send_button.configure(
            state="disabled"
        )

        self.message_input.configure(
            state="disabled"
        )

        # Get the selected model
        selected_model_name = self.model_selector.get()

        # Get its OpenRouter model ID
        selected_model_id = MODELS[selected_model_name]

        # Start background request
        threading.Thread(
            target=self.ask_gemini,
            args=(message, image_path, audio_bytes, selected_model_id),
            daemon=True
                    ).start()

    # ---------------- GEMINI REQUEST ----------------

    def ask_gemini(
    self,
    message,
    image_path=None,
    audio_bytes=None,
    model_id=None
):

        try:

            for chunk in self.ai.stream_response(
                message,
                image_path=image_path,
                audio_bytes=audio_bytes,
                model_id=model_id
            ):

                self.response_queue.put(
                    ("chunk", chunk)
                )

            self.response_queue.put(
                ("done", None)
            )

        except Exception as error:

            self.response_queue.put(
                ("error", str(error))
            )

    # ---------------- RECEIVE RESPONSE ----------------

    def process_queue(self):

        try:

            while True:

                event, content = self.response_queue.get_nowait()

                if event == "chunk":

                    self.current_response += content

                    self.assistant_label.configure(
                        text=self.current_response.replace("**", "")
                    )

                    self.scroll_to_bottom()

                elif event == "done":

                    self.is_busy = False

                    self.message_input.configure(
                        state="normal"
                    )

                    self.send_button.configure(
                        state="normal",
                        text="↑",
                    )

                    self.message_input.focus_set()

                    self.mic_button.configure(
                        state="normal",
                        image=self.mic_icon,
                        text="",
                        fg_color="#334155",
                    )

                elif event == "error":

                    self.assistant_label.configure(
                        text="Error: " + content
                    )

                    self.is_busy = False

                    self.message_input.configure(
                        state="normal"
                    )

                    self.send_button.configure(
                        state="normal",
                        text="↑",
                    )
                    self.mic_button.configure(
                        state="normal",
                        image=self.mic_icon,
                        text="",
                        fg_color="#334155",
                    )
                

        except queue.Empty:
            pass

        self.after(50, self.process_queue)

    # ---------------- NEW CHAT ----------------

    def new_chat(self):

        if self.is_busy:
            return

        self.ai.new_chat()

        for widget in self.chat_frame.winfo_children():
            widget.destroy()

        self.header_title.configure(
            text="New Chat"
        )

        self.show_welcome()

        self.message_input.delete(
            "1.0",
            "end"
        )

    # ---------------- CLOSE APPLICATION ----------------

    def close_app(self):
        
        if self.is_busy:
            messagebox.showwarning(
                "Warning",
                "Please wait for the current request to finish."
            )
            return
        if self.is_recording:
            self.recorder.stop_recording()
        self.ai.close()
        self.destroy()


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    app = MyAI()
    app.mainloop()