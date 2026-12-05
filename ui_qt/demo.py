# -*- coding: utf-8 -*-
"""Демонстрационный запуск без графического окна (для Docker)."""
from __future__ import annotations

import logging

from turing.examples import get_example
from turing.machine import Machine
from turing.program import Program
from turing.tape import Tape

from .logging_setup import setup_logging
from .storage import Storage


def run_demo() -> int:
    """Прогоняет пример, сохраняет результат в базу и печатает отчёт."""
    logger = setup_logging()
    storage = Storage()
    example = get_example("addition")
    program = Program.parse(example.program_text)
    tape = Tape.from_text(example.tape_text)
    machine = Machine(program, tape, example.suggested_limit)
    machine.run()

    print("Машина Тьюринга — демонстрационный запуск")
    print(f"Пример: {example.title}")
    print(f"Шагов: {machine.steps}")
    print(f"Состояние: {machine.state}")
    print(f"Статус: {machine.status_text}")
    print(f"Лента: {machine.tape.to_text()}")
    print(f"Сообщение: {machine.stop_message}")

    run_id = storage.save(
        example.title,
        example.program_text,
        example.tape_text,
        f"{machine.status_text}: {machine.stop_message}",
        machine.steps,
    )
    print(f"Сохранено в базу: №{run_id}, всего записей: {len(storage.all())}")
    logger.info("Демо завершено, запуск №%s", run_id)
    return 0
