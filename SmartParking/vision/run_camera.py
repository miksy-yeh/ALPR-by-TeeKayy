"""Mở cửa sổ xem trực tiếp từ webcam, video hoặc camera IP."""

import argparse
from pathlib import Path

from vision.camera import Camera


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preview frames from a webcam, video file, or IP camera."
    )
    parser.add_argument(
        "--source",
        help="Webcam index, video path, or camera URL. Overrides the role setting.",
    )
    parser.add_argument(
        "--role",
        choices=("entry", "exit"),
        default="entry",
        help="Camera role to preview (default: entry).",
    )
    parser.add_argument(
        "--delay-ms",
        type=int,
        default=33,
        help="Preview refresh interval in milliseconds (default: 33).",
    )
    args = parser.parse_args()
    if args.delay_ms < 1:
        parser.error("--delay-ms must be at least 1.")

    source = args.source
    if source is None:
        from config import load_config

        settings = load_config()
        source = (
            settings.camera_entry_source
            if args.role == "entry"
            else settings.camera_exit_source
        )
    if source is None:
        parser.error(
            f"Set CAMERA_{args.role.upper()}_SOURCE in .env or pass --source."
        )

    try:
        import cv2
        import tkinter as tk
        from PIL import Image, ImageTk
    except ImportError as exc:
        raise RuntimeError("Camera preview requires OpenCV and Pillow.") from exc

    source_path = Path(source).expanduser()
    is_video_file = source_path.is_file()
    camera = Camera(source)
    camera.open()
    root = tk.Tk()
    root.title(f"SmartParking - {args.role} camera (Q/Esc to quit)")
    image_label = tk.Label(root)
    image_label.pack()
    status_label = tk.Label(root, text="")
    status_label.pack()

    def close() -> None:
        camera.release()
        root.destroy()

    def update_frame() -> None:
        if not root.winfo_exists():
            return
        frame = camera.read()
        if frame is None:
            if is_video_file:
                status_label.configure(text="Video reached its end.")
                return
            status_label.configure(
                text="No frame received. Check camera permissions/device use."
            )
            root.after(500, update_frame)
            return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)
        image.thumbnail((1280, 720))
        photo = ImageTk.PhotoImage(image)
        image_label.configure(image=photo)
        image_label.image = photo
        status_label.configure(text=f"{args.role} camera | source={source}")
        root.after(args.delay_ms, update_frame)

    root.bind("q", lambda _event: close())
    root.bind("<Escape>", lambda _event: close())
    root.protocol("WM_DELETE_WINDOW", close)
    try:
        root.after(0, update_frame)
        root.mainloop()
    finally:
        camera.release()
        if root.winfo_exists():
            root.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
