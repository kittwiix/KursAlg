# -*- coding: utf-8 -*-
"""Веб-версия интерпретатора машины Тьюринга на FastAPI."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from turing.errors import TuringError
from turing.examples import EXAMPLES, get_example
from turing.machine import Machine
from turing.program import Program
from turing.tape import Tape
from ui_qt.storage import Storage

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

DEFAULT_PROGRAM = """q0 1 -> q0 1 R
q0 _ -> qz _ N"""


def make_frames(snapshots, limit=200):
    """Собираю кадры для анимации ленты: символы всех клеток и позиция головки."""
    if not snapshots:
        return [{"cells": ["_"], "head": 0}]
    # окно ленты беру по крайним непустым клеткам и головке за весь прогон
    positions = [head for head, _ in snapshots]
    for _, cells in snapshots:
        positions.extend(cells)
    left = min(positions) - 3
    right = max(positions) + 5
    step = max(1, len(snapshots) // limit)
    frames = []
    for head, cells in snapshots[::step]:
        frames.append({
            "cells": [cells.get(pos, "_") for pos in range(left, right + 1)],
            "head": head - left,
        })
    if frames[-1]["head"] != snapshots[-1][0] - left:
        head, cells = snapshots[-1]
        frames.append({
            "cells": [cells.get(pos, "_") for pos in range(left, right + 1)],
            "head": head - left,
        })
    return frames


def create_app(storage: Storage | None = None) -> FastAPI:
    """Создаёт приложение с указанным или обычным хранилищем."""
    storage = storage or Storage()

    app = FastAPI(title="Машина Тьюринга")
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
    app.state.storage = storage

    def render(request: Request, program: str = DEFAULT_PROGRAM, tape: str = "111|",
               limit: int = 1000, title: str = "Новый запуск", result=None,
               error: str = "", message: str = ""):
        """Собирает страницу с текущими данными и историей запусков."""
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "program": program,
                "tape": tape,
                "limit": limit,
                "title": title,
                "result": result,
                "error": error,
                "message": message,
                "examples": EXAMPLES,
                "history": storage.all(),
            },
        )

    @app.get("/")
    def index(request: Request, example: str = "", run_id: int | None = None,
              message: str = ""):
        """Главная страница: форма, готовые примеры и история."""
        if example:
            item = get_example(example)
            return render(request, item.program_text, item.tape_text,
                          item.suggested_limit, item.title, message=message)
        if run_id is not None:
            run = storage.get(run_id)
            if run is not None:
                return render(request, run["program"], run["tape"], 1000,
                              run["title"], message=f"Загружен запуск №{run['id']}")
        return render(request, message=message)

    @app.post("/run")
    def run_program(request: Request, program: str = Form(""),
                    tape: str = Form(""), limit: int = Form(1000),
                    title: str = Form("")):
        """Выполняет программу и показывает результат с журналом шагов."""
        try:
            parsed = Program.parse(program)
            start_tape = Tape.from_text(tape)
            machine = Machine(parsed, start_tape, max(1, limit))
            trace = []
            snapshots = []
            while not machine.is_finished:
                entry = machine.step()
                if entry is None:
                    break
                trace.append(entry)
                snapshots.append((machine.tape.head, machine.tape.snapshot()))
        except TuringError as error:
            return render(request, program, tape, limit, title, error=str(error))
        frames = make_frames(snapshots)
        cells = [
            {"pos": index, "sym": symbol, "head": index == frames[-1]["head"]}
            for index, symbol in enumerate(frames[-1]["cells"])
        ]
        result = {
            "cells": cells,
            "frames": json.dumps(frames, ensure_ascii=False),
            "status": machine.status_text,
            "steps": machine.steps,
            "state": machine.state,
            "message": machine.stop_message,
            "tape": machine.tape.to_text(),
            "head": machine.tape.head,
            "trace": trace[-200:],
        }
        return render(request, program, tape, limit, title, result=result)

    @app.post("/save")
    def save_run(title: str = Form(""), program: str = Form(""),
                 tape: str = Form(""), result: str = Form(""),
                 steps: int = Form(0)):
        """Сохраняет текущий запуск в базу SQLite."""
        storage.save(title or "Без названия", program, tape, result, steps)
        return RedirectResponse("/?message=Запуск сохранён в базу", status_code=303)

    @app.post("/history/{run_id}/delete")
    def delete_run(run_id: int):
        """Удаляет одну запись истории."""
        storage.delete(run_id)
        return RedirectResponse("/?message=Запись удалена", status_code=303)

    @app.post("/history/clear")
    def clear_history():
        """Очищает всю историю запусков."""
        storage.clear()
        return RedirectResponse("/?message=История очищена", status_code=303)

    @app.get("/health")
    def health():
        """Проверка, что сервис запущен."""
        return {"status": "ok"}

    return app


app = create_app()
