"""Generate synthetic transcripts without external data or model calls."""

import argparse
import random
from pathlib import Path

DIALOGUE = (
    (
        "Can we confirm the budget for the next release?",
        "The team needs another week to finish testing the new dashboard.",
        "I will send the revised schedule to the customer this afternoon.",
        "We should review the feedback before we decide on the launch date.",
    ),
    (
        "Чи можемо ми підтвердити бюджет на наступний випуск?",
        "Команді потрібен ще тиждень для перевірки нової панелі.",
        "Сьогодні я надішлю клієнту оновлений графік роботи.",
        "Перегляньмо відгуки перед тим, як визначити дату запуску.",
    ),
    (
        "¿Podemos confirmar el presupuesto para la próxima versión?",
        "El equipo necesita otra semana para probar el nuevo panel.",
        "Esta tarde enviaré el calendario actualizado al cliente.",
        "Revisemos los comentarios antes de decidir la fecha de lanzamiento.",
    ),
)


def timestamp(seconds: int, separator: str) -> str:
    return f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}{separator}000"


def transcript(number: int, extension: str, rng: random.Random) -> str:
    language = DIALOGUE[(number - 1) % len(DIALOGUE)]
    blocks = ["WEBVTT"] if extension == "vtt" else []
    for turn in range(rng.randint(12, 60)):
        speaker = ("Alex", "Sam", "Lee")[turn % 3]
        line = language[0] if not turn else rng.choice(language)
        text = f"{line} Project{number:05d}." if not turn else line
        if extension == "txt":
            blocks.append(f"{speaker}: {text}")
            continue
        start = turn * 9
        separator = "," if extension == "srt" else "."
        timing = f"{timestamp(start, separator)} --> {timestamp(start + 8, separator)}"
        if extension == "srt":
            blocks.append(f"{turn + 1}\n{timing}\n{speaker}: {text}")
        else:
            blocks.append(f"{timing}\n<v {speaker}>{text}")
    return ("\n" if extension == "txt" else "\n\n").join(blocks) + "\n"


def generate(out: Path, meetings: int, seed: int) -> list[Path]:
    if meetings < 1:
        raise ValueError("meetings must be positive")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("output directory must be empty")
    rng = random.Random(seed)
    files = []
    for number in range(1, meetings + 1):
        extension = ("txt", "vtt", "srt")[(number - 1) % 3]
        path = out / f"meeting-{number:05d}.{extension}"
        path.write_bytes(transcript(number, extension, rng).encode())
        files.append(path)
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--meetings", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    generate(args.out, args.meetings, args.seed)
