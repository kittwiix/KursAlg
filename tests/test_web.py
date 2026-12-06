# -*- coding: utf-8 -*-
"""Тесты веб-версии: страницы, выполнение, ошибки и история."""

import pytest
from fastapi.testclient import TestClient

from ui_qt.storage import Storage
from web.app import create_app

PROGRAM = """q0 1 -> q0 1 R
q0 _ -> qz _ N"""


@pytest.fixture()
def client(tmp_path):
    """Клиент с отдельной базой во временной папке."""
    app = create_app(Storage(tmp_path / "web.db"))
    return TestClient(app)


def test_index_opens(client):
    """Главная страница отдаётся и содержит форму."""
    response = client.get("/")
    assert response.status_code == 200
    assert "Машина Тьюринга" in response.text
    assert "Программа и лента" in response.text


def test_health(client):
    """Служебная проверка отвечает ok."""
    assert client.get("/health").json() == {"status": "ok"}


def test_example_fills_form(client):
    """Готовый пример подставляет свою программу."""
    response = client.get("/?example=addition")
    assert response.status_code == 200
    assert "Сложение" in response.text


def test_run_program(client):
    """Программа выполняется и показывает журнал шагов."""
    response = client.post("/run", data={
        "title": "Проверка",
        "program": PROGRAM,
        "tape": "111|",
        "limit": "1000",
    })
    assert response.status_code == 200
    assert "Результат" in response.text
    assert "Журнал выполнения" in response.text


def test_run_bad_program(client):
    """Ошибка разбора показывается на странице, приложение не падает."""
    response = client.post("/run", data={
        "title": "Ошибка",
        "program": "это не программа",
        "tape": "1",
        "limit": "10",
    })
    assert response.status_code == 200
    assert "Ошибка" in response.text


def test_save_and_history(client):
    """Сохранённый запуск виден в истории."""
    client.post("/save", data={
        "title": "Мой запуск",
        "program": PROGRAM,
        "tape": "111|",
        "result": "Останов по состоянию qz",
        "steps": "4",
    })
    assert "Мой запуск" in client.get("/").text


def test_delete_run(client):
    """Запись удаляется из истории."""
    client.post("/save", data={
        "title": "Удаляемый",
        "program": PROGRAM,
        "tape": "111|",
        "result": "Останов",
        "steps": "4",
    })
    client.post("/history/1/delete")
    assert "Удаляемый" not in client.get("/").text


def test_load_run(client):
    """Загруженный запуск возвращается в поля формы."""
    client.post("/save", data={
        "title": "Загружаемый",
        "program": PROGRAM,
        "tape": "111|",
        "result": "Останов",
        "steps": "4",
    })
    assert "Загружаемый" in client.get("/?run_id=1").text

def test_tape_is_drawn(client):
    """На странице результата рисуется лента с подсветкой головки."""
    response = client.post("/run", data={
        "title": "Лента",
        "program": PROGRAM,
        "tape": "111|",
        "limit": "1000",
    })
    assert "tape-viewport" in response.text
    assert 'id="tapeFrames"' in response.text
    assert "cell head" in response.text
