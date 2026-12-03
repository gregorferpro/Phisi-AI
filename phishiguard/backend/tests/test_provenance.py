"""Procedencia del correo y señales de estafa (sin conexión: las consultas externas se simulan)."""

from email import policy
from email.parser import Parser

import pytest

from app.services.provenance_service import Lookups, build_provenance, lookalike_brand, origin_server, registrable_domain

YAPE_GENUINE = """\
Delivered-To: yo@gmail.com
Received: by 2002:a05:6a10:1234 with SMTP id abc; Tue, 4 Nov 2026 20:29:00 -0800 (PST)
Received: from mail.bcp.com.bo (mail.bcp.com.bo. [200.105.140.10])
        by mx.google.com with ESMTPS id xyz; Tue, 4 Nov 2026 20:28:59 -0800 (PST)
Received: from internal (10.1.2.3) by mail.bcp.com.bo; Tue, 4 Nov 2026 20:28:58 -0400
Authentication-Results: mx.google.com; dkim=pass header.i=@bcp.com.bo header.s=s1; spf=pass (google.com: domain of
 notificacionesyape@bcp.com.bo designates 200.105.140.10 as permitted sender) smtp.mailfrom=notificacionesyape@bcp.com.bo;
 dmarc=pass (p=REJECT sp=REJECT dis=NONE) header.from=bcp.com.bo
From: Yape <notificacionesyape@bcp.com.bo>
To: yo@gmail.com
Subject: Transferencia QR - Yape
Content-Type: text/plain; charset=utf-8

Hola, recibiste una transferencia por QR. Revisa el detalle en la aplicación.
"""

FAKE_PAYPAL = """\
Received: from vps-1234.hosting.ru (vps-1234.hosting.ru [185.22.33.44])
        by mx.google.com with ESMTP id q1; Tue, 4 Nov 2026 10:00:00 -0800 (PST)
Authentication-Results: mx.google.com; spf=fail smtp.mailfrom=paypa1-support.com; dkim=none; dmarc=fail header.from=paypa1-support.com
From: "PayPal Security" <security@paypa1-support.com>
Reply-To: soporte.paypal.verify@gmail.com
Return-Path: <bounce@hosting.ru>
Subject: Urgent: your account will be suspended
Content-Type: text/plain; charset=utf-8

Your account will be suspended within 24 hours. Confirm your password and card number at
http://paypa1-verify-account.com/login immediately.
"""


class FakeLookups(Lookups):
    def __init__(self, ages=None):
        super().__init__(enabled=True, fetch=self._fake)
        self.ages = ages or {}
        self.urls = []

    def _fake(self, url):
        self.urls.append(url)
        if "ipwho.is" in url:
            ip = url.rsplit("/", 1)[1]
            places = {"200.105.140.10": ("Bolivia", "BO", "La Paz", "Banco de Crédito de Bolivia"),
                      "185.22.33.44": ("Russia", "RU", "Moscow", "Hosting VPS")}
            country, code, city, isp = places[ip]
            return {"success": True, "country": country, "country_code": code, "city": city, "connection": {"isp": isp}}
        domain = url.rsplit("/", 1)[1]
        if domain in self.ages:
            return {"events": [{"eventAction": "registration", "eventDate": self.ages[domain]}]}
        return None


def parse(raw):
    return Parser(policy=policy.default).parsestr(raw)


def test_genuine_bank_email_is_verified():
    message = parse(YAPE_GENUINE)
    lookups = FakeLookups(ages={"bcp.com.bo": "1998-03-10T00:00:00Z"})
    result = build_provenance(message, None, "Hola, recibiste una transferencia por QR.", lookups)
    assert result["sender"]["address"] == "notificacionesyape@bcp.com.bo"
    assert result["authentication"] == {"spf": "pass", "dkim": "pass", "dmarc": "pass",
                                        "dkim_domain": "bcp.com.bo", "spf_domain": "bcp.com.bo"}
    assert result["origin"]["ip"] == "200.105.140.10" and result["origin"]["host"] == "mail.bcp.com.bo"
    assert result["origin"]["location"]["country"] == "Bolivia" and result["origin"]["location"]["city"] == "La Paz"
    assert result["sender"]["domain_age_days"] > 9000
    assert result["verdict"] == "verificado" and result["positives"] and not result["signals"]


def test_spoofed_paypal_is_probable_scam():
    message = parse(FAKE_PAYPAL)
    body = message.get_content()
    lookups = FakeLookups(ages={"paypa1-support.com": "2026-10-20T00:00:00Z"})
    result = build_provenance(message, None, body, lookups, model_phishing=True)
    texts = " | ".join(s["text"] for s in result["signals"])
    assert result["verdict"] == "probable_estafa"
    assert result["origin"]["location"]["country"] == "Russia"
    assert "falló" in texts and "imitar a «paypal»" in texts and "soporte.paypal.verify@gmail.com" in texts
    assert "registró hace solo" in texts and "paypa1-verify-account.com" in texts
    assert "Pide contraseñas" in texts and "Mete prisa" in texts
    assert any(s["severity"] == "alta" for s in result["signals"])


def test_without_headers_uses_sender_and_body_only():
    result = build_provenance(None, "Soporte <soporte@micr0soft-help.com>", "Ganaste un premio, envía tu PIN", None)
    assert result["headers_available"] is False and result["origin"] is None
    assert result["verdict"] == "probable_estafa"
    assert result["sender"]["domain"] == "micr0soft-help.com"


def test_lookups_disabled_do_not_call_network():
    calls = []
    lookups = Lookups(enabled=False, fetch=lambda url: calls.append(url))
    build_provenance(parse(YAPE_GENUINE), None, "texto", lookups)
    assert calls == []


@pytest.mark.parametrize("domain, expected", [
    ("paypa1-support.com", "paypal"), ("secure-g00gle.net", "google"), ("paypal.com", None),
    ("mail.google.com", None), ("bcp.com.bo", None), ("yape-premios.xyz", "yape"), ("example.com", None),
])
def test_lookalike_brand(domain, expected):
    assert lookalike_brand(domain) == expected


def test_registrable_domain_and_private_ips():
    assert registrable_domain("mail.bcp.com.bo") == "bcp.com.bo"
    assert registrable_domain("a.b.example.com") == "example.com"
    only_private = parse("Received: from x (y [10.0.0.1]) by z\nFrom: a@b.com\n\nhola")
    assert origin_server(only_private) is None


def test_gmail_sync_stores_provenance(settings):
    import dataclasses
    import urllib.parse
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import login
    from tests.test_mailbox import FakeGoogle, link

    import base64
    fake = FakeGoogle()
    fake.messages = {"y1": base64.urlsafe_b64encode(YAPE_GENUINE.encode()).decode().rstrip("=")}
    app = create_app(dataclasses.replace(
        settings, google_client_id="cliente.apps.googleusercontent.com", google_client_secret="secreto-del-cliente"))
    with TestClient(app, follow_redirects=False) as client:
        login(client)
        client.app.state.google_transport = fake
        client.app.state.lookups = FakeLookups(ages={"bcp.com.bo": "1998-03-10T00:00:00Z"})
        link(client)
        client.post("/api/mailbox/sync")
        item = client.get("/api/analyses").json()["items"][0]
        detail = client.get(f"/api/analyses/{item['id']}").json()
        assert detail["provenance"]["verdict"] == "verificado"
        assert detail["provenance"]["origin"]["location"]["city"] == "La Paz"


def test_sync_backfills_provenance_of_old_analyses(settings):
    import base64
    import dataclasses

    from fastapi.testclient import TestClient
    from sqlalchemy import update

    from app.main import create_app
    from app.models.analysis import Analysis
    from tests.conftest import login
    from tests.test_mailbox import FakeGoogle, link

    fake = FakeGoogle()
    fake.messages = {"y1": base64.urlsafe_b64encode(YAPE_GENUINE.encode()).decode().rstrip("=")}
    app = create_app(dataclasses.replace(
        settings, google_client_id="cliente.apps.googleusercontent.com", google_client_secret="secreto-del-cliente"))
    with TestClient(app, follow_redirects=False) as client:
        login(client)
        client.app.state.google_transport = fake
        link(client)
        client.post("/api/mailbox/sync")
        with client.app.state.session_factory() as db:  # simula un análisis de la versión anterior
            db.execute(update(Analysis).values(provenance=None))
            db.commit()
        second = client.post("/api/mailbox/sync").json()
        assert second["analyzed"] == 0 and second["skipped"] == 1
        item = client.get("/api/analyses").json()["items"][0]
        assert client.get(f"/api/analyses/{item['id']}").json()["provenance"]["verdict"] == "verificado"


def test_manual_raw_email_includes_provenance(client):
    client.app.state.lookups = FakeLookups(ages={"paypa1-support.com": "2026-10-20T00:00:00Z"})
    data = client.post("/api/analyze", json={"raw_email": FAKE_PAYPAL}).json()
    assert data["provenance"]["verdict"] == "probable_estafa"
    assert data["provenance"]["reply_to"] == "soporte.paypal.verify@gmail.com"
