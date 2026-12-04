"""Read a white-oriented, borderless 8x8 board in a calibrated style and enumerate mate in one."""
import argparse
from pathlib import Path

import chess
from PIL import Image


def read_glyphs(image):
    if image.width != image.height or image.width % 8:
        raise ValueError("Use a square, borderless board with eight equal cells per side.")
    side = image.width // 8
    cells = {}
    for square in chess.SQUARES:
        col = chess.square_file(square)
        row = 7 - chess.square_rank(square)
        tile = image.crop((col * side, row * side, (col + 1) * side, (row + 1) * side))
        # This theme uses pure black or white ink. Its square labels use muted colors.
        dark, light = set(), set()
        for i, (red, green, blue) in enumerate(tile.getdata()):
            if max(red, green, blue) < 20:
                dark.add(i)
            elif min(red, green, blue) > 245:
                light.add(i)
        cells[square] = (dark, light)
    return cells


def read_position(image, labels):
    cells = read_glyphs(image.convert("RGB"))
    templates = {}
    for entry in labels.split(","):
        name, symbol = entry.split("=")
        piece = chess.Piece.from_symbol(symbol)
        mask = cells[chess.parse_square(name)][int(piece.color)]
        if not mask or piece in templates:
            raise ValueError(f"Invalid or duplicate reference glyph: {entry}")
        templates[piece] = mask

    board = chess.Board.empty()
    for square, (dark, light) in cells.items():
        if not dark and not light:
            continue
        white = len(light) > len(dark)
        ink = light if white else dark
        scores = sorted(((len(ink & mask) / len(ink | mask), piece.symbol())
                         for piece, mask in templates.items() if piece.color == white), reverse=True)
        if not scores or scores[0][0] < 0.85 or (len(scores) > 1 and scores[0][0] - scores[1][0] < 0.05):
            raise ValueError(f"Inspect {chess.square_name(square)} and calibrate a matching glyph.")
        board.set_piece_at(square, chess.Piece.from_symbol(scores[0][1]))
    return board


def mating_moves(board):
    wins = []
    for move in list(board.legal_moves):
        san = board.san(move)
        board.push(move)
        if board.is_checkmate():
            wins.append((move.uci(), san))
        board.pop()
    return sorted(wins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--labels", required=True, help="comma-separated samples, e.g. a8=r,c6=n")
    parser.add_argument("--castling", default="-", help="FEN castling rights, if known")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with Image.open(args.image) as image:
        board = read_position(image, args.labels)
    board.set_castling_fen(args.castling)
    if not board.is_valid():
        raise ValueError(f"Invalid position: {board.fen()}")
    wins = mating_moves(board)
    print(board)
    print(f"FEN: {board.fen()}")
    print(f"Legal white moves: {board.legal_moves.count()}")
    print(f"Mate in one: {wins}")
    if not wins:
        raise SystemExit("No mate in one. This position needs a deeper search.")
    args.output.write_text("".join(uci + "\n" for uci, _ in wins), encoding="ascii")


if __name__ == "__main__":
    main()
