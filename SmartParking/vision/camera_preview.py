"""Hiển thị đồng thời hình ảnh trực tiếp từ camera vào và camera ra."""

from typing import Any


def show_camera_previews(
    cameras: tuple[Any, Any],
    delay_ms: int = 33,
) -> None:
    try:
        import cv2
        import tkinter as tk
        from PIL import Image, ImageTk
    except ImportError as exc:
        raise RuntimeError(
            "Xem camera cần OpenCV, Tkinter và Pillow."
        ) from exc

    root = tk.Tk()
    root.withdraw()
    windows: list[tuple[Any, Any, Any, str]] = []

    def close() -> None:
        root.quit()

    for role, camera in zip(("entry", "exit"), cameras):
        window = tk.Toplevel(root)
        window.title(f"SmartParking - Camera {role}")
        image_label = tk.Label(window)
        image_label.pack()
        window.protocol("WM_DELETE_WINDOW", close)
        windows.append((window, camera, image_label, role))

    def update_frame(window: Any, camera: Any, label: Any, role: str) -> None:
        if not window.winfo_exists():
            return

        frame = camera.read()
        if frame is None:
            label.configure(text=f"Camera {role}: chưa nhận được hình ảnh")
            root.after(500, update_frame, window, camera, label, role)
            return

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb_frame)
        image.thumbnail((960, 540))
        photo = ImageTk.PhotoImage(image)
        label.configure(image=photo, text="")
        label.image = photo
        root.after(delay_ms, update_frame, window, camera, label, role)

    try:
        for window, camera, image_label, role in windows:
            root.after(0, update_frame, window, camera, image_label, role)
        root.mainloop()
    finally:
        for window, _camera, _label, _role in windows:
            if window.winfo_exists():
                window.destroy()
        root.destroy()
