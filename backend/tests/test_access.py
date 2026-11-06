from sqlalchemy import text

from app.db import get_engine
from tests.conftest import auth, register


def test_stranger_post_is_hidden_until_accepted(client):
    ada = register(client, "ada@example.com", "Ada Cole")
    ben = register(client, "ben@example.com", "Ben Ibarra")
    created = client.post(
        "/api/posts",
        headers=auth(ben["token"]),
        json={"body": "A note from Ben"},
    )
    assert created.status_code == 201, created.text
    post_id = created.json()["id"]

    feed = client.get("/api/feed", headers=auth(ada["token"]))
    assert feed.status_code == 200
    assert post_id not in {item["id"] for item in feed.json()["items"]}

    hidden = client.get(f"/api/posts/{post_id}", headers=auth(ada["token"]))
    assert hidden.status_code == 404

    request = client.post(
        "/api/connections",
        headers=auth(ada["token"]),
        json={"user_id": ben["user"]["id"]},
    )
    assert request.status_code == 201, request.text
    accepted = client.post(
        f"/api/connections/{request.json()['id']}/accept",
        headers=auth(ben["token"]),
    )
    assert accepted.status_code == 200, accepted.text

    feed_after = client.get("/api/feed", headers=auth(ada["token"]))
    assert post_id in {item["id"] for item in feed_after.json()["items"]}
    visible = client.get(f"/api/posts/{post_id}", headers=auth(ada["token"]))
    assert visible.status_code == 200


def test_only_addressee_can_accept(client):
    ada = register(client, "ada@example.com", "Ada Cole")
    ben = register(client, "ben@example.com", "Ben Ibarra")
    request = client.post(
        "/api/connections",
        headers=auth(ada["token"]),
        json={"user_id": ben["user"]["id"]},
    )
    assert request.status_code == 201, request.text
    connection_id = request.json()["id"]

    denied = client.post(
        f"/api/connections/{connection_id}/accept",
        headers=auth(ada["token"]),
    )
    assert denied.status_code == 403

    allowed = client.post(
        f"/api/connections/{connection_id}/accept",
        headers=auth(ben["token"]),
    )
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "accepted"


def test_only_owner_can_edit_profile_or_delete_post(client):
    ada = register(client, "ada@example.com", "Ada Cole", headline="Keeper of records")
    ben = register(client, "ben@example.com", "Ben Ibarra")

    experience = client.post(
        "/api/users/me/experiences",
        headers=auth(ada["token"]),
        json={
            "title": "Archivist",
            "company": "North Archive",
            "start_date": "2020-01-01",
            "description": "Catalogues.",
        },
    )
    assert experience.status_code == 201, experience.text
    experience_id = experience.json()["id"]

    stolen = client.patch(
        f"/api/users/me/experiences/{experience_id}",
        headers=auth(ben["token"]),
        json={"title": "Not yours"},
    )
    assert stolen.status_code == 404

    renamed = client.patch(
        "/api/users/me",
        headers=auth(ada["token"]),
        json={"headline": "Lead archivist"},
    )
    assert renamed.status_code == 200
    ben_view = client.get(f"/api/users/{ada['user']['id']}", headers=auth(ben["token"]))
    assert ben_view.json()["headline"] == "Lead archivist"
    assert ben_view.json()["experiences"][0]["title"] == "Archivist"

    post = client.post(
        "/api/posts",
        headers=auth(ada["token"]),
        json={"body": "Ada's note"},
    )
    assert post.status_code == 201, post.text
    post_id = post.json()["id"]

    stranger_delete = client.delete(f"/api/posts/{post_id}", headers=auth(ben["token"]))
    assert stranger_delete.status_code == 404

    connected = client.post(
        "/api/connections",
        headers=auth(ben["token"]),
        json={"user_id": ada["user"]["id"]},
    )
    assert client.post(
        f"/api/connections/{connected.json()['id']}/accept",
        headers=auth(ada["token"]),
    ).status_code == 200

    forbidden = client.delete(f"/api/posts/{post_id}", headers=auth(ben["token"]))
    assert forbidden.status_code == 403

    deleted = client.delete(f"/api/posts/{post_id}", headers=auth(ada["token"]))
    assert deleted.status_code == 204
    missing = client.get(f"/api/posts/{post_id}", headers=auth(ada["token"]))
    assert missing.status_code == 404


def test_comments_list_oldest_first(client):
    ada = register(client, "ada@example.com", "Ada Cole")
    post = client.post(
        "/api/posts",
        headers=auth(ada["token"]),
        json={"body": "A note with a thread"},
    )
    assert post.status_code == 201, post.text
    post_id = post.json()["id"]

    earlier = client.post(
        f"/api/posts/{post_id}/comments",
        headers=auth(ada["token"]),
        json={"body": "Earlier note"},
    )
    later = client.post(
        f"/api/posts/{post_id}/comments",
        headers=auth(ada["token"]),
        json={"body": "Later note"},
    )
    assert earlier.status_code == 201, earlier.text
    assert later.status_code == 201, later.text

    listed = client.get(f"/api/posts/{post_id}/comments", headers=auth(ada["token"]))
    assert listed.status_code == 200, listed.text
    assert [comment["body"] for comment in listed.json()] == ["Earlier note", "Later note"]

    with get_engine().begin() as conn:
        conn.execute(text("UPDATE comments SET created_at = now()"))

    tied = client.get(f"/api/posts/{post_id}/comments", headers=auth(ada["token"]))
    assert tied.status_code == 200, tied.text
    ids = [comment["id"] for comment in tied.json()]
    assert ids == sorted(ids)


def test_search_matches_headline_and_excludes_self(client):
    ada = register(client, "ada@example.com", "Ada Cole", headline="Quilt conservation lead")
    ben = register(client, "ben@example.com", "Ben Ibarra", headline="Quilt conservation lead")

    found = client.get("/api/search/people", params={"q": "Quilt conservation"}, headers=auth(ada["token"]))
    assert found.status_code == 200, found.text
    ids = [person["id"] for person in found.json()]
    assert ben["user"]["id"] in ids
    assert ada["user"]["id"] not in ids
    assert found.json()[0]["headline"] == "Quilt conservation lead"
