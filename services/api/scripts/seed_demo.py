from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import httpx

MARKER = "[FALA-DEMO-v1]"
PASSWORD_ENV = "FALAPRAMIM_DEMO_PASSWORD"
TIMEZONE = "America/Bahia"


def make_item(
    key: str,
    name: str,
    kind: str,
    category: str,
    price_cents: int,
    *,
    stock: int = 0,
    minimum: int = 0,
    duration: int | None = None,
    featured: bool = False,
) -> dict[str, object]:
    workflow = [
        {
            "title": "Confirmar pedido e disponibilidade",
            "stage": 10,
            "due_offset_value": 30,
            "due_offset_unit": "minutes",
        },
        {
            "title": "Preparar ou executar o atendimento",
            "stage": 20,
            "due_offset_value": 2,
            "due_offset_unit": "hours",
        },
        {
            "title": "Conferir entrega, retirada ou conclusão",
            "stage": 30,
            "due_offset_value": 1,
            "due_offset_unit": "days",
        },
    ]
    return {
        "key": key,
        "name": name,
        "kind": kind,
        "category": category,
        "price_cents": price_cents,
        "stock_qty": stock,
        "min_stock_qty": minimum,
        "duration_minutes": duration,
        "featured": featured,
        "workflow": workflow,
    }


BUSINESSES: list[dict[str, object]] = [
    {
        "key": "padaria",
        "name": "Padaria Pão da Praça — DEMO",
        "owner": ("dona.padaria@demo.falapramim.test", "Marina Santos"),
        "image": "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("gerente.padaria@demo.falapramim.test", "Lívia Nascimento", "manager"),
            ("entregador.lia@demo.falapramim.test", "Lia Carvalho", "courier"),
        ],
        "items": [
            make_item(
                "pao_frances",
                "Pão francês · 6 unidades",
                "product",
                "Padaria",
                600,
                stock=42,
                minimum=12,
                featured=True,
            ),
            make_item(
                "pao_queijo",
                "Pão de queijo · 400 g",
                "product",
                "Padaria",
                1890,
                stock=18,
                minimum=5,
            ),
            make_item(
                "bolo_aipim",
                "Bolo de aipim · 500 g",
                "product",
                "Bolos",
                2400,
                stock=14,
                minimum=4,
                featured=True,
            ),
            make_item(
                "cuscuz",
                "Flocão de milho · 500 g",
                "product",
                "Mercearia",
                850,
                stock=20,
                minimum=5,
            ),
            make_item(
                "cocada",
                "Cocada cremosa · 4 unidades",
                "product",
                "Doces",
                1600,
                stock=3,
                minimum=5,
            ),
            make_item(
                "cafe",
                "Café moído · 250 g",
                "product",
                "Mercearia",
                2350,
                stock=22,
                minimum=6,
            ),
        ],
    },
    {
        "key": "feira",
        "name": "Feira Raízes do Cabula — DEMO",
        "owner": ("produtora.feira@demo.falapramim.test", "Joana Almeida"),
        "image": "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("produtor.feira@demo.falapramim.test", "Rafael Santos", "worker"),
        ],
        "items": [
            make_item(
                "banana",
                "Banana-prata · 1 kg",
                "product",
                "Hortifruti",
                890,
                stock=32,
                minimum=8,
                featured=True,
            ),
            make_item(
                "tomate",
                "Tomate salada · 1 kg",
                "product",
                "Hortifruti",
                1090,
                stock=24,
                minimum=7,
            ),
            make_item(
                "mandioca",
                "Mandioca descascada · 1 kg",
                "product",
                "Hortifruti",
                950,
                stock=18,
                minimum=5,
            ),
            make_item(
                "temperos",
                "Cheiro-verde · 1 molho",
                "product",
                "Hortifruti",
                450,
                stock=15,
                minimum=5,
            ),
            make_item(
                "ovos",
                "Ovos caipiras · 12 unidades",
                "product",
                "Mercearia",
                1800,
                stock=4,
                minimum=6,
            ),
            make_item(
                "cesta",
                "Cesta da semana · seleção da feira",
                "product",
                "Cestas",
                6500,
                stock=10,
                minimum=3,
                featured=True,
            ),
        ],
    },
    {
        "key": "emporio",
        "name": "Empório Pitanga e Cia — DEMO",
        "owner": ("dono.emporio@demo.falapramim.test", "Paulo Ribeiro"),
        "image": "https://images.unsplash.com/photo-1442512595331-e89e73853f31?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("financeiro.emporio@demo.falapramim.test", "Nina Costa", "finance"),
            ("gerente.emporio@demo.falapramim.test", "Caio Barros", "manager"),
        ],
        "items": [
            make_item(
                "cafe_especial",
                "Café especial · 250 g",
                "product",
                "Cafés",
                3400,
                stock=16,
                minimum=4,
                featured=True,
            ),
            make_item(
                "mel",
                "Mel de abelha · 300 g",
                "product",
                "Mercearia",
                2500,
                stock=11,
                minimum=3,
            ),
            make_item(
                "granola",
                "Granola artesanal · 300 g",
                "product",
                "Mercearia",
                2200,
                stock=13,
                minimum=4,
            ),
            make_item(
                "queijo",
                "Queijo coalho · 500 g",
                "product",
                "Laticínios",
                2900,
                stock=9,
                minimum=3,
            ),
            make_item(
                "azeite_dende",
                "Azeite de dendê · 200 ml",
                "product",
                "Mercearia",
                1600,
                stock=8,
                minimum=3,
            ),
            make_item(
                "cesta_cafe",
                "Cesta de café da manhã",
                "product",
                "Cestas",
                8900,
                stock=7,
                minimum=2,
                featured=True,
            ),
        ],
    },
    {
        "key": "atelie",
        "name": "Ateliê Maré Alta — DEMO",
        "owner": ("artesa.atelie@demo.falapramim.test", "Bia Oliveira"),
        "image": "https://images.unsplash.com/photo-1490312278390-ab64016e0aa9?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("artesa.mar@demo.falapramim.test", "Marta Luz", "worker"),
        ],
        "items": [
            make_item(
                "ecobag",
                "Ecobag de algodão estampada",
                "product",
                "Artesanato",
                3990,
                stock=12,
                minimum=3,
                featured=True,
            ),
            make_item(
                "brinco",
                "Brinco de cerâmica feito à mão",
                "product",
                "Acessórios",
                4800,
                stock=8,
                minimum=2,
            ),
            make_item(
                "pano_bordado",
                "Pano de prato bordado",
                "product",
                "Casa",
                3200,
                stock=10,
                minimum=3,
            ),
            make_item(
                "necessaire",
                "Necessaire impermeável",
                "product",
                "Acessórios",
                4500,
                stock=9,
                minimum=3,
            ),
            make_item(
                "porta_copos",
                "Kit de porta-copos em fibra natural",
                "product",
                "Casa",
                5500,
                stock=6,
                minimum=2,
            ),
            make_item(
                "vela",
                "Vela aromática artesanal",
                "product",
                "Casa",
                4200,
                stock=7,
                minimum=2,
                featured=True,
            ),
        ],
    },
    {
        "key": "salao",
        "name": "Salão Dendê e Tranças — DEMO",
        "owner": ("dona.salao@demo.falapramim.test", "Cris Santana"),
        "image": "https://images.unsplash.com/photo-1560066984-138dadb4c035?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("cabeleireira.joana@demo.falapramim.test", "Joana Freitas", "worker"),
        ],
        "items": [
            make_item(
                "oleo_capilar",
                "Óleo capilar nutritivo · 100 ml",
                "product",
                "Cabelo",
                4500,
                stock=14,
                minimum=4,
            ),
            make_item(
                "shampoo",
                "Shampoo sem sulfato · 300 ml",
                "product",
                "Cabelo",
                3800,
                stock=11,
                minimum=3,
            ),
            make_item(
                "creme_pentear",
                "Creme para pentear · 300 ml",
                "product",
                "Cabelo",
                3200,
                stock=10,
                minimum=3,
            ),
            make_item(
                "manicure",
                "Manicure",
                "service",
                "Unhas",
                4000,
                duration=45,
                featured=True,
            ),
            make_item("pedicure", "Pedicure", "service", "Unhas", 4000, duration=45),
            make_item(
                "pe_mao",
                "Pé e mão",
                "service",
                "Unhas",
                7000,
                duration=60,
                featured=True,
            ),
            make_item(
                "esmalte_gel",
                "Esmaltação em gel",
                "service",
                "Unhas",
                8000,
                duration=75,
            ),
            make_item("escova", "Escova", "service", "Cabelo", 6000, duration=60),
            make_item(
                "corte", "Corte feminino", "service", "Cabelo", 10000, duration=60
            ),
        ],
    },
    {
        "key": "pet",
        "name": "Patas & Afetos Pet — DEMO",
        "owner": ("dono.pet@demo.falapramim.test", "Davi Menezes"),
        "image": "https://images.unsplash.com/photo-1543466835-00a7907e9de1?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("banhista.luana@demo.falapramim.test", "Luana Pires", "worker"),
            ("entregador.patas@demo.falapramim.test", "Ivo Lima", "courier"),
        ],
        "items": [
            make_item(
                "racao",
                "Ração para cães · 1 kg",
                "product",
                "Pet",
                2750,
                stock=20,
                minimum=6,
                featured=True,
            ),
            make_item(
                "areia",
                "Areia higiênica para gatos · 4 kg",
                "product",
                "Pet",
                3600,
                stock=12,
                minimum=4,
            ),
            make_item(
                "brinquedo_pet",
                "Brinquedo de corda",
                "product",
                "Pet",
                1800,
                stock=15,
                minimum=4,
            ),
            make_item(
                "shampoo_pet",
                "Shampoo neutro para pets · 500 ml",
                "product",
                "Pet",
                2500,
                stock=3,
                minimum=5,
            ),
            make_item(
                "banho_pequeno",
                "Banho · porte pequeno",
                "service",
                "Banho e tosa",
                5990,
                duration=60,
                featured=True,
            ),
            make_item(
                "tosa_higienica",
                "Tosa higiênica · porte pequeno",
                "service",
                "Banho e tosa",
                7490,
                duration=60,
            ),
            make_item(
                "tosa_bebe",
                "Banho e tosa bebê · porte pequeno",
                "service",
                "Banho e tosa",
                13990,
                duration=90,
            ),
        ],
    },
    {
        "key": "oficina",
        "name": "Oficina Giro Certo — DEMO",
        "owner": ("dono.oficina@demo.falapramim.test", "Rui Mendes"),
        "image": "https://images.unsplash.com/photo-1485965120184-e220f721d03e?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("mecanico.igor@demo.falapramim.test", "Igor Tavares", "worker"),
            ("entregador.giro@demo.falapramim.test", "Nando Reis", "courier"),
            ("gerente.giro@demo.falapramim.test", "Sol Azevedo", "manager"),
        ],
        "items": [
            make_item(
                "camara",
                "Câmara de ar · aro 29",
                "product",
                "Bicicletas",
                3990,
                stock=9,
                minimum=3,
            ),
            make_item(
                "luz_bike",
                "Luz traseira recarregável",
                "product",
                "Bicicletas",
                2990,
                stock=8,
                minimum=2,
            ),
            make_item(
                "limpeza_bike",
                "Limpeza e lubrificação de bicicleta",
                "service",
                "Oficina",
                6500,
                duration=60,
                featured=True,
            ),
            make_item(
                "revisao_bike",
                "Revisão básica de bicicleta",
                "service",
                "Oficina",
                12000,
                duration=90,
                featured=True,
            ),
            make_item(
                "freio_bike",
                "Regulagem de freios",
                "service",
                "Oficina",
                5000,
                duration=45,
            ),
            make_item(
                "troca_camara",
                "Troca de câmara de ar",
                "service",
                "Oficina",
                3500,
                duration=45,
            ),
        ],
    },
    {
        "key": "casa",
        "name": "Casa em Ordem Serviços — DEMO",
        "owner": ("coordenadora.casa@demo.falapramim.test", "Rita Nogueira"),
        "image": "https://images.unsplash.com/photo-1581578731548-c64695cc6952?auto=format&fit=crop&w=900&q=80",
        "staff": [
            ("tecnica.lar@demo.falapramim.test", "Malu Rocha", "worker"),
            ("financeiro.casa@demo.falapramim.test", "Vini Melo", "finance"),
        ],
        "items": [
            make_item(
                "kit_buchas",
                "Kit de parafusos e buchas",
                "product",
                "Ferragens",
                1890,
                stock=16,
                minimum=4,
            ),
            make_item(
                "torneira",
                "Instalação de torneira",
                "service",
                "Hidráulica",
                9500,
                duration=60,
                featured=True,
            ),
            make_item(
                "chuveiro",
                "Troca de chuveiro elétrico",
                "service",
                "Elétrica",
                16000,
                duration=90,
            ),
            make_item(
                "reparo_casa",
                "Pequenos reparos residenciais",
                "service",
                "Manutenção",
                12000,
                duration=60,
            ),
            make_item(
                "limpeza_casa",
                "Limpeza residencial · até 3 horas",
                "service",
                "Limpeza",
                24000,
                duration=180,
                featured=True,
            ),
            make_item(
                "montagem",
                "Montagem de móvel · até 2 horas",
                "service",
                "Montagem",
                18000,
                duration=120,
            ),
            make_item(
                "prateleira",
                "Instalação de prateleira",
                "service",
                "Montagem",
                8500,
                duration=60,
            ),
        ],
    },
]

NICHE_BUSINESSES: list[dict[str, object]] = [
    {
        "key": "mecanica_auto",
        "name": "Auto Mecânica Ponto Certo — DEMO",
        "owner": (
            "mecanico.rafael@demo.falapramim.test",
            "Rafael Almeida",
        ),
        "image": "https://images.unsplash.com/photo-1486262715619-67b85e0b08d3?auto=format&fit=crop&w=900&q=80",
        "staff": [],
        "items": [
            make_item(
                "filtro_oleo",
                "Filtro de óleo · linha popular",
                "product",
                "Peças automotivas",
                3590,
                stock=14,
                minimum=4,
            ),
            make_item(
                "diagnostico_auto",
                "Diagnóstico mecânico automotivo",
                "service",
                "Mecânica automotiva",
                8990,
                duration=60,
                featured=True,
            ),
            make_item(
                "revisao_freios",
                "Revisão de freios",
                "service",
                "Mecânica automotiva",
                24000,
                duration=120,
            ),
        ],
    },
    {
        "key": "eletrica_residencial",
        "name": "Eletricista Luz Segura — DEMO",
        "owner": (
            "eletricista.marcos@demo.falapramim.test",
            "Marcos Oliveira",
        ),
        "image": "https://images.unsplash.com/photo-1621905251918-48416bd8575a?auto=format&fit=crop&w=900&q=80",
        "staff": [],
        "items": [
            make_item(
                "disjuntor_bipolar",
                "Disjuntor bipolar · 20 A",
                "product",
                "Material elétrico",
                5290,
                stock=10,
                minimum=3,
            ),
            make_item(
                "instalacao_tomada",
                "Instalação de tomada",
                "service",
                "Serviços de eletricista",
                9500,
                duration=60,
                featured=True,
            ),
            make_item(
                "revisao_eletrica",
                "Revisão elétrica residencial básica",
                "service",
                "Serviços de eletricista",
                28000,
                duration=120,
            ),
        ],
    },
    {
        "key": "alvenaria",
        "name": "Construção e Reparos do Antônio — DEMO",
        "owner": (
            "pedreiro.antonio@demo.falapramim.test",
            "Antônio Santos",
        ),
        "image": "https://images.unsplash.com/photo-1504307651254-35680f356dfd?auto=format&fit=crop&w=900&q=80",
        "staff": [],
        "items": [
            make_item(
                "argamassa_ac2",
                "Argamassa AC-II · 20 kg",
                "product",
                "Material de construção",
                3290,
                stock=20,
                minimum=5,
            ),
            make_item(
                "reparo_alvenaria",
                "Reparo de alvenaria · até 2 horas",
                "service",
                "Pedreiro e alvenaria",
                26000,
                duration=120,
                featured=True,
            ),
            make_item(
                "assentamento_revestimento",
                "Assentamento de revestimento · atendimento-base",
                "service",
                "Pedreiro e alvenaria",
                42000,
                duration=240,
            ),
        ],
    },
    {
        "key": "mobilidade_entregas",
        "name": "Rota Certa Mobilidade e Entregas — DEMO",
        "owner": (
            "motorista.luiz@demo.falapramim.test",
            "Luiz Ferreira",
        ),
        "image": "https://images.unsplash.com/photo-1549317661-bd32c8ce0db2?auto=format&fit=crop&w=900&q=80",
        "staff": [
            (
                "entregador.davi@demo.falapramim.test",
                "Davi Costa",
                "courier",
            ),
        ],
        "items": [
            make_item(
                "corrida_urbana_base",
                "Motorista particular · trecho urbano (preço-base DEMO)",
                "service",
                "Motorista e transporte",
                5500,
                duration=60,
                featured=True,
            ),
            make_item(
                "entrega_pacote_pequeno",
                "Entrega por entregador · pacote pequeno (taxa fixa DEMO)",
                "service",
                "Entregas locais",
                2400,
                duration=60,
            ),
        ],
    },
]

ALL_BUSINESSES = BUSINESSES + NICHE_BUSINESSES

CUSTOMERS: list[tuple[str, str]] = [
    ("cliente.ana@demo.falapramim.test", "Ana Ribeiro"),
    ("cliente.bruno@demo.falapramim.test", "Bruno Nascimento"),
    ("cliente.caio@demo.falapramim.test", "Caio Ferreira"),
    ("cliente.diana@demo.falapramim.test", "Diana Souza"),
    ("cliente.enzo@demo.falapramim.test", "Enzo Martins"),
    ("cliente.fernanda@demo.falapramim.test", "Fernanda Lima"),
    ("cliente.gabriel@demo.falapramim.test", "Gabriel Santos"),
    ("cliente.helena@demo.falapramim.test", "Helena Costa"),
    ("cliente.igor@demo.falapramim.test", "Igor Almeida"),
    ("cliente.julia@demo.falapramim.test", "Júlia Rocha"),
    ("cliente.kaue@demo.falapramim.test", "Kauê Oliveira"),
    ("cliente.luana@demo.falapramim.test", "Luana Barros"),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Carrega dados fictícios no servidor local de demonstração."
    )
    parser.add_argument(
        "--api-url",
        default="http://127.0.0.1:18766",
        help="Endereço do servidor local de teste (porta 18766).",
    )
    parser.add_argument(
        "--confirm-demo-database",
        action="store_true",
        help="Confirma que a base em --api-url é exclusiva para demonstração.",
    )
    return parser.parse_args()


class DemoApi:
    def __init__(self, base_url: str, timeout: float = 20) -> None:
        self.client = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)

    def request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        expected: tuple[int, ...] = (200,),
        **kwargs: object,
    ) -> object:
        headers = dict(kwargs.pop("headers", {}) or {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        response = self.client.request(method, path, headers=headers, **kwargs)
        if response.status_code not in expected:
            detail = response.text[:600]
            raise RuntimeError(
                f"{method} {path} retornou HTTP {response.status_code}: {detail}"
            )
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    def close(self) -> None:
        self.client.close()


def register_or_login(api: DemoApi, email: str, name: str, password: str) -> str:
    registered = api.request(
        "POST",
        "/auth/register",
        json={"email": email, "name": name, "password": password},
        expected=(201, 409),
    )
    if isinstance(registered, dict) and "access_token" in registered:
        return str(registered["access_token"])
    logged_in = api.request(
        "POST",
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert isinstance(logged_in, dict)
    return str(logged_in["access_token"])


def create_or_get_business(
    api: DemoApi, owner_token: str, public_name: str
) -> dict[str, object]:
    businesses = api.request("GET", "/businesses", token=owner_token)
    assert isinstance(businesses, list)
    for business in businesses:
        if business.get("public_name") == public_name:
            return business
    created = api.request(
        "POST",
        "/businesses",
        token=owner_token,
        json={
            "public_name": public_name,
            "timezone": TIMEZONE,
            "default_currency": "BRL",
        },
        expected=(201,),
    )
    assert isinstance(created, dict)
    return created


def ensure_team_member(
    api: DemoApi,
    business_id: str,
    owner_token: str,
    staff_token: str,
    email: str,
    role: str,
) -> None:
    members = api.request(
        "GET",
        f"/businesses/{business_id}/members",
        token=owner_token,
    )
    assert isinstance(members, list)
    member = next((row for row in members if row.get("email") == email), None)
    if member is None:
        member = api.request(
            "POST",
            f"/businesses/{business_id}/members",
            token=owner_token,
            json={"email": email, "role": role},
            expected=(201,),
        )
        assert isinstance(member, dict)
    if member.get("status") == "invited":
        api.request(
            "POST",
            f"/businesses/{business_id}/members/{member['id']}/accept",
            token=staff_token,
        )


def product_payload(item: dict[str, object], image_url: str) -> dict[str, object]:
    return {
        "kind": item["kind"],
        "name": item["name"],
        "category": item["category"],
        "description": (
            f"{MARKER} Registro sintético para testes do fluxo comercial. "
            "Sem venda ou serviço real."
        ),
        "price_cents": item["price_cents"],
        "duration_minutes": item["duration_minutes"],
        "is_active": True,
        "featured": item["featured"],
        "image_urls": [image_url],
        "video_urls": [],
        "default_workflow_template": item["workflow"],
        "stock_qty": item["stock_qty"],
        "min_stock_qty": item["min_stock_qty"],
        "ingredients": [],
    }


def ensure_products(
    api: DemoApi,
    business: dict[str, object],
    owner_token: str,
    items: list[dict[str, object]],
    image_url: str,
) -> dict[str, str]:
    business_id = str(business["id"])
    headers = {"X-Business-Id": business_id}
    existing = api.request("GET", "/products/mine", token=owner_token, headers=headers)
    assert isinstance(existing, list)
    by_name = {row["name"]: row for row in existing}
    ids: dict[str, str] = {}
    for item in items:
        row = by_name.get(str(item["name"]))
        if row is None:
            row = api.request(
                "POST",
                "/products",
                token=owner_token,
                headers=headers,
                json=product_payload(item, image_url),
                expected=(201,),
            )
            assert isinstance(row, dict)
        ids[str(item["key"])] = str(row["id"])
    return ids


def seed_niche_businesses(api: DemoApi, password: str) -> dict[str, int]:
    """Add role-specific marketplace examples without touching base demo data."""
    users: dict[str, str] = {}
    created_offers = 0
    for business in NICHE_BUSINESSES:
        owner_email, owner_name = business["owner"]
        owner_token = register_or_login(api, owner_email, owner_name, password)
        users[owner_email] = owner_token
        staff = business["staff"]
        assert isinstance(staff, list)
        for staff_email, staff_name, _role in staff:
            users[staff_email] = register_or_login(
                api, staff_email, staff_name, password
            )

        created_business = create_or_get_business(
            api, owner_token, str(business["name"])
        )
        business_id = str(created_business["id"])
        for staff_email, _staff_name, role in staff:
            ensure_team_member(
                api,
                business_id,
                owner_token,
                users[staff_email],
                staff_email,
                role,
            )

        items = business["items"]
        assert isinstance(items, list)
        ensure_products(
            api,
            created_business,
            owner_token,
            items,
            str(business["image"]),
        )
        created_offers += len(items)
        service_hours(api, business_id, owner_token)

    return {
        "businesses": len(NICHE_BUSINESSES),
        "accounts": len(users),
        "offers": created_offers,
    }


def service_hours(api: DemoApi, business_id: str, owner_token: str) -> None:
    days = [
        {"weekday": weekday, "opens_minute": 540, "closes_minute": 1020}
        for weekday in range(6)
    ]
    api.request(
        "PUT",
        f"/businesses/{business_id}/service-hours",
        token=owner_token,
        json={"days": days},
    )


def next_slot(
    api: DemoApi,
    business_id: str,
    product_id: str,
    ordinal: int,
) -> str:
    today = datetime.now(ZoneInfo(TIMEZONE)).date()
    for offset in range(3, 35):
        service_date: date = today + timedelta(days=offset)
        slots = api.request(
            "POST",
            f"/businesses/{business_id}/available-service-slots",
            json={
                "date": service_date.isoformat(),
                "items": [{"product_id": product_id, "quantity": 1}],
            },
        )
        assert isinstance(slots, list)
        if slots:
            return str(slots[min(ordinal, len(slots) - 1)]["starts_at"])
    raise RuntimeError(f"Nenhuma vaga encontrada para o negócio {business_id}")


def create_order(
    api: DemoApi,
    *,
    customer_token: str,
    owner_token: str,
    business_id: str,
    items: list[dict[str, object]],
    target_status: str,
    key: str,
    appointment_start_at: str | None = None,
    shipping: bool = False,
    customer_index: int = 0,
) -> None:
    payload: dict[str, object] = {
        "items": items,
        "delivery_method": "shipping" if shipping else "pickup",
        "payment_plan": "pix_full",
    }
    if shipping:
        payload["shipping_address"] = (
            f"Rua Simulada, {customer_index + 1} — Bairro Modelo, Salvador/BA"
        )
    if appointment_start_at:
        payload["appointment_start_at"] = appointment_start_at
    created = api.request(
        "POST",
        "/orders",
        token=customer_token,
        expected=(201,),
        headers={"Idempotency-Key": f"falademo-v1-{key}"},
        json=payload,
    )
    assert isinstance(created, dict)
    order_id = str(created["id"])
    owner_headers = {"X-Business-Id": business_id}
    if target_status == "CANCELED":
        api.request(
            "PATCH",
            f"/orders/{order_id}/status",
            token=owner_token,
            headers=owner_headers,
            json={"status": "CANCELED"},
        )
        return
    api.request(
        "PATCH",
        f"/orders/{order_id}/status",
        token=owner_token,
        headers=owner_headers,
        json={"status": "PAID"},
    )
    if target_status != "PAID":
        api.request(
            "PATCH",
            f"/orders/{order_id}/status",
            token=owner_token,
            headers=owner_headers,
            json={"status": target_status},
        )


def seed(api: DemoApi, password: str) -> dict[str, str]:
    users: dict[str, str] = {}
    for business in ALL_BUSINESSES:
        email, name = business["owner"]
        users[email] = register_or_login(api, email, name, password)
        for staff_email, staff_name, _role in business["staff"]:
            users[staff_email] = register_or_login(
                api, staff_email, staff_name, password
            )
    for email, name in CUSTOMERS:
        users[email] = register_or_login(api, email, name, password)

    businesses_by_key: dict[str, dict[str, object]] = {}
    product_ids: dict[str, dict[str, str]] = {}
    for business in ALL_BUSINESSES:
        owner_email, _owner_name = business["owner"]
        owner_token = users[owner_email]
        created_business = create_or_get_business(
            api, owner_token, str(business["name"])
        )
        business_id = str(created_business["id"])
        businesses_by_key[str(business["key"])] = created_business
        for staff_email, _staff_name, role in business["staff"]:
            ensure_team_member(
                api,
                business_id,
                owner_token,
                users[staff_email],
                staff_email,
                role,
            )
        items = business["items"]
        assert isinstance(items, list)
        image_url = str(business["image"])
        product_ids[str(business["key"])] = ensure_products(
            api,
            created_business,
            owner_token,
            items,
            image_url,
        )
        if any(item["kind"] == "service" for item in items):
            service_hours(api, business_id, owner_token)

    physical_business_keys = ["padaria", "feira", "emporio", "atelie"]
    service_business_keys = ["salao", "pet", "oficina", "casa"]
    customer_tokens = [users[email] for email, _name in CUSTOMERS]
    customer_count = len(CUSTOMERS)
    order_count = 0

    for customer_index in range(customer_count):
        business_key = physical_business_keys[customer_index % 4]
        order_number = customer_index // 4
        business = next(row for row in BUSINESSES if row["key"] == business_key)
        owner_email, _ = business["owner"]
        items = business["items"]
        assert isinstance(items, list)
        products = [row for row in items if row["kind"] == "product"]
        first = products[order_number % len(products)]
        second = products[(order_number + 2) % len(products)]
        order_items = [
            {"product_id": product_ids[business_key][str(first["key"])], "quantity": 1}
        ]
        if order_number != 1:
            order_items.append(
                {
                    "product_id": product_ids[business_key][str(second["key"])],
                    "quantity": 1,
                }
            )
        status_by_order = ["COMPLETED", "DISPATCHED", "PAID"][order_number]
        create_order(
            api,
            customer_token=customer_tokens[customer_index],
            owner_token=users[owner_email],
            business_id=str(businesses_by_key[business_key]["id"]),
            items=order_items,
            target_status=status_by_order,
            key=f"produto-{customer_index + 1}",
            shipping=order_number == 1,
            customer_index=customer_index,
        )
        order_count += 1

        service_key = service_business_keys[customer_index % 4]
        service_number = customer_index // 4
        service_business = next(row for row in BUSINESSES if row["key"] == service_key)
        service_owner_email, _ = service_business["owner"]
        service_items = [
            row for row in service_business["items"] if row["kind"] == "service"
        ]
        selected_service = service_items[service_number % len(service_items)]
        selected_product_id = product_ids[service_key][str(selected_service["key"])]
        appointment_start = next_slot(
            api,
            str(businesses_by_key[service_key]["id"]),
            selected_product_id,
            ordinal=service_number,
        )
        service_status = ["PAID", "IN_PROGRESS", "CANCELED"][service_number]
        create_order(
            api,
            customer_token=customer_tokens[customer_index],
            owner_token=users[service_owner_email],
            business_id=str(businesses_by_key[service_key]["id"]),
            items=[{"product_id": selected_product_id, "quantity": 1}],
            target_status=service_status,
            key=f"servico-{customer_index + 1}",
            appointment_start_at=appointment_start,
            customer_index=customer_index,
        )
        order_count += 1

    return {
        "users": str(len(users)),
        "businesses": str(len(ALL_BUSINESSES)),
        "products_and_services": str(
            sum(len(row["items"]) for row in ALL_BUSINESSES)
        ),
        "customers": str(customer_count),
        "orders": str(order_count),
    }


def main() -> int:
    args = parse_args()
    parsed_url = urlparse(args.api_url)
    if (
        parsed_url.scheme != "http"
        or parsed_url.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed_url.port != 18766
    ):
        print(
            "Por segurança, o seed só aceita localhost na porta 18766.", file=sys.stderr
        )
        return 2
    if not args.confirm_demo_database:
        print(
            "Confirme que 18766 aponta para o banco temporário de demonstração "
            "com --confirm-demo-database.",
            file=sys.stderr,
        )
        return 2
    password = os.environ.get(PASSWORD_ENV, "")
    if len(password) < 12:
        print(
            f"Defina {PASSWORD_ENV} com pelo menos 12 caracteres de teste.",
            file=sys.stderr,
        )
        return 2

    api = DemoApi(args.api_url)
    try:
        health = api.request("GET", "/health")
        assert isinstance(health, dict) and health.get("status") == "ok"
        existing_demo = api.request("GET", "/products", params={"q": MARKER})
        assert isinstance(existing_demo, list)
        if existing_demo:
            summary = seed_niche_businesses(api, password)
            print("Novos nichos de demonstração adicionados ou conferidos.")
            for key, value in summary.items():
                print(f"{key}={value}")
            return 0
        summary = seed(api, password)
        print("Demonstração carregada no servidor local.")
        for key, value in summary.items():
            print(f"{key}={value}")
        print(
            "Os usuários compartilham a senha de teste informada "
            "por variável de ambiente."
        )
        return 0
    except (
        httpx.HTTPError,
        RuntimeError,
        KeyError,
        AssertionError,
        StopIteration,
    ) as exc:
        print(f"Falha ao preparar a demonstração: {exc}", file=sys.stderr)
        return 1
    finally:
        api.close()


if __name__ == "__main__":
    raise SystemExit(main())
