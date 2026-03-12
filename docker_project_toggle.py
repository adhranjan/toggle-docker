#!/usr/bin/env python3

import gi
import subprocess
import threading

gi.require_version("Gtk", "4.0")
gi.require_version("Notify", "0.7")
from gi.repository import Gtk, Notify, GLib

# Path to your Docker Compose project
PROJECT_PATH = "/home/ranjan/Desktop/BMS/bms-images"

# Initialize notifications
Notify.init("Docker Toggle App")


def send_notification(title, message):
    """Show a desktop notification"""
    notification = Notify.Notification.new(title, message)
    notification.show()


class DockerToggle(Gtk.Application):
    def __init__(self):
        super().__init__()

    def is_running(self):
        """Check if any container in this compose project is running"""
        try:
            result = subprocess.run(
                ["docker", "compose", "ps", "-q"],
                cwd=PROJECT_PATH,
                capture_output=True,
                text=True
            )
            return result.stdout.strip() != ""
        except Exception as e:
            send_notification("Docker Toggle Error", str(e))
            return False

    def toggle(self, button):
        """Run Docker commands asynchronously in a separate thread"""
        # Disable the button and set temporary text
        if self.is_running():
            self.button.set_label("Stopping...")
        else:
            self.button.set_label("Starting...")
        self.button.set_sensitive(False)  # disable button during operation

        threading.Thread(target=self._toggle_worker, daemon=True).start()

    def _toggle_worker(self):
        """Worker thread to run Docker commands and schedule GUI updates"""
        try:
            if self.is_running():
                subprocess.run(["docker", "compose", "down"], cwd=PROJECT_PATH, check=True)
                message = "Project stopped successfully 🛑"
            else:
                subprocess.run(["docker", "compose", "up", "-d"], cwd=PROJECT_PATH, check=True)
                message = "Project started successfully ✅"

            # Schedule GUI update in main thread
            GLib.idle_add(self._update_ui_callback, message)

        except subprocess.CalledProcessError as e:
            GLib.idle_add(self._update_ui_callback, f"Command failed: {e}")
        except Exception as e:
            GLib.idle_add(self._update_ui_callback, str(e))

    def _update_ui_callback(self, message):
        """Runs on the main GTK thread after Docker command completes"""
        # Update status label and button text
        if self.is_running():
            self.status.set_label("Running")
            self.button.set_label("Stop")
        else:
            self.status.set_label("Stopped")
            self.button.set_label("Start")

        # Re-enable the button
        self.button.set_sensitive(True)

        # Show notification
        send_notification("Docker Project", message)

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self)
        window.set_title("Docker Project Controller")
        window.set_default_size(260, 140)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(20)
        box.set_margin_bottom(20)
        box.set_margin_start(20)
        box.set_margin_end(20)

        self.status = Gtk.Label()
        self.button = Gtk.Button()
        self.button.connect("clicked", self.toggle)

        box.append(Gtk.Label(label="Docker Compose Project"))
        box.append(self.status)
        box.append(self.button)

        window.set_child(box)

        self.update_status()
        window.present()

    def update_status(self):
        """Initial status update when window opens"""
        if self.is_running():
            self.status.set_label("Running")
            self.button.set_label("Stop")
        else:
            self.status.set_label("Stopped")
            self.button.set_label("Start")


if __name__ == "__main__":
    app = DockerToggle()
    app.run(None)
