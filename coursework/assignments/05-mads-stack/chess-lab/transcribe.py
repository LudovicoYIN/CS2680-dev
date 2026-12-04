"""Ask a local vision-language model to transcribe the board, keeping its unedited reply."""
import argparse
import json
from pathlib import Path
import time

import torch
import transformers
from transformers import AutoModelForImageTextToText, AutoProcessor


PROMPT = (
    "Transcribe this chessboard into the piece-placement field of FEN. "
    "The image is oriented with White at the bottom. Read from a8 to h8, then rank 7 to rank 1. "
    "Use uppercase for white, lowercase for black, digits for empty squares, and slashes between ranks. "
    "Return only the eight ranks. Do not calculate a move."
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    processor = AutoProcessor.from_pretrained(args.model, local_files_only=True)
    message = [{"role": "user", "content": [
        {"type": "image", "url": str(args.image.resolve(strict=True))},
        {"type": "text", "text": PROMPT},
    ]}]
    inputs = processor.apply_chat_template(message, add_generation_prompt=True, tokenize=True,
        return_dict=True, return_tensors="pt", enable_thinking=False)
    start = time.monotonic()
    model = AutoModelForImageTextToText.from_pretrained(
        args.model, local_files_only=True, dtype=torch.float32, attn_implementation="eager"
    ).to("cpu").eval()
    loaded = time.monotonic()
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=96, do_sample=False)
    length = inputs["input_ids"].shape[-1]
    answer = processor.decode(output[0, length:], skip_special_tokens=True).strip()
    result = {
        "model": args.model.name, "device": "cpu", "threads": 4, "dtype": "float32",
        "transformers": transformers.__version__, "torch": torch.__version__, "prompt": PROMPT,
        "image_grid": inputs["image_grid_thw"].tolist(), "input_tokens": length, "answer": answer,
        "completion_tokens": output.shape[-1] - length, "load_s": loaded - start,
        "inference_s": time.monotonic() - loaded,
    }
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(answer)


if __name__ == "__main__":
    main()
