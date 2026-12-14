"""Supabase CRUD의 입력과 반환 위치를 확인한다."""

import os

from supabase import Client, create_client


def get_client() -> Client:
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


def create_note(client: Client, title: str) -> dict:
    return client.table("notes").insert({"title": title}).execute().data[0]


def list_notes(client: Client) -> list[dict]:
    return client.table("notes").select("id,title").order("id").execute().data


def update_note(client: Client, note_id: int, title: str) -> dict:
    return client.table("notes").update({"title": title}).eq("id", note_id).execute().data[0]


def delete_note(client: Client, note_id: int) -> None:
    client.table("notes").delete().eq("id", note_id).execute()

