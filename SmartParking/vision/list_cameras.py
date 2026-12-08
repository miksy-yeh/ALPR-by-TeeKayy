"""Dò chỉ số camera mà OpenCV có thể mở và đọc frame."""

import argparse


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Probe webcam indexes and report whether frames are available."
    )
    parser.add_argument(
        "--max-index",
        type=int,
        default=5,
        help="Probe indexes from 0 up to (but not including) this value.",
    )
    args = parser.parse_args()
    if args.max_index < 1:
        parser.error("--max-index must be at least 1.")

    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError(
            "OpenCV is required. Install it with: python -m pip install opencv-python"
        ) from exc

    found = False
    for index in range(args.max_index):
        capture = cv2.VideoCapture(index)
        try:
            if not capture.isOpened():
                continue
            found = True
            success, frame = capture.read()
            if success and frame is not None:
                print(f"index {index}: frame OK, size={frame.shape[1]}x{frame.shape[0]}")
            else:
                print(f"index {index}: opens, but no frame (busy, permission, or driver)")
        finally:
            capture.release()

    if not found:
        print("No camera indexes opened. Check connection, driver, and permissions.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
