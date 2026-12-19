"""Pure helpers for the Relatório da Call: default rubric, prompt, scoring and talk share.

No FastAPI, Pydantic or database imports, so the logic can be tested with the standard
library alone. The model is never trusted with arithmetic: it gives one 0-10 score per
criterion and this module computes each pillar (mean of its criteria) and the overall
score (mean of the pillars).
"""

from __future__ import annotations

import re

# Proposta inicial da rubrica DEF. Cada usuário pode trocar nomes, critérios e pilares.
DEFAULT_RUBRIC: dict = {
    "name": "DEF",
    "pillars": [
        {
            "key": "D",
            "name": "Descoberta",
            "criteria": [
                {"name": "Situação atual mapeada", "description": "Entendeu como o cliente trabalha hoje e o que já tentou."},
                {"name": "Dor quantificada pelo cliente", "description": "O próprio cliente chegou a um número ou impacto concreto."},
                {"name": "Urgência e consequência", "description": "Ficou claro o que acontece se nada mudar."},
                {"name": "Quem decide e orçamento", "description": "Sabe quem participa da decisão e de onde sai o dinheiro."},
            ],
        },
        {
            "key": "E",
            "name": "Encaixe",
            "criteria": [
                {"name": "Solução ligada às dores ditas", "description": "Apresentou o produto a partir do que o cliente falou."},
                {"name": "Checagem de interesse", "description": "Fez perguntas durante a apresentação, sem monólogo."},
                {"name": "Prova relevante", "description": "Usou caso, número ou exemplo parecido com o cliente."},
                {"name": "Tratamento de objeções", "description": "Entendeu a objeção com pergunta antes de responder."},
            ],
        },
        {
            "key": "F",
            "name": "Fechamento",
            "criteria": [
                {"name": "Pedido claro de compromisso", "description": "Pediu a decisão de forma direta."},
                {"name": "Preço comparado ao ganho", "description": "Comparou o investimento com a dor que o cliente quantificou."},
                {"name": "Próximo passo com data", "description": "Saiu da call com dia e hora marcados."},
                {"name": "Controle da conversa", "description": "Conduziu a call e não deixou o próximo passo na mão do cliente."},
            ],
        },
    ],
}

HANDLING_VALUES = ("bem", "parcial", "mal", "não tratada")
RISK_VALUES = ("alto", "médio", "baixo")
INTEREST_VALUES = ("alto", "médio", "baixo", "incerto")


def _clamp_score(value) -> int | None:
    try:
        number = round(float(value))
    except (TypeError, ValueError):
        return None
    return max(0, min(10, number))


def _mean(values: list[float]) -> float:
    return round(sum(values) / len(values), 1) if values else 0.0


def score_report(rubric: dict, ai_pillars: list) -> tuple[list[dict], float]:
    """Builds the pillar list in rubric order from the model's per-criterion scores.

    Pillars are matched by key (then by position); criteria by name (then by position).
    A criterion the model left out keeps score None and is left out of the mean.
    """
    ai_pillars = [p for p in (ai_pillars or []) if isinstance(p, dict)]
    by_key = {str(p.get("key", "")).strip().upper(): p for p in ai_pillars}
    pillars: list[dict] = []
    for index, pillar in enumerate(rubric["pillars"]):
        source = by_key.get(pillar["key"].strip().upper())
        if source is None and index < len(ai_pillars):
            source = ai_pillars[index]
        source_criteria = [c for c in ((source or {}).get("criteria") or []) if isinstance(c, dict)]
        by_name = {str(c.get("name", "")).strip().lower(): c for c in source_criteria}
        criteria: list[dict] = []
        for c_index, criterion in enumerate(pillar["criteria"]):
            found = by_name.get(criterion["name"].strip().lower())
            if found is None and c_index < len(source_criteria):
                found = source_criteria[c_index]
            found = found or {}
            criteria.append({
                "name": criterion["name"],
                "score": _clamp_score(found.get("score")),
                "evidence": str(found.get("evidence") or "").strip() or "Sem evidência na transcrição.",
            })
        scored = [c["score"] for c in criteria if c["score"] is not None]
        pillars.append({"key": pillar["key"], "name": pillar["name"], "score": _mean(scored), "criteria": criteria})
    overall = _mean([p["score"] for p in pillars])
    return pillars, overall


_LINE = re.compile(r"^\s*(?:\[?\(?(\d{1,2}:\d{2}(?::\d{2})?)\)?\]?\s*[-–]?\s*)?([^:\n]{1,40}?)\s*:\s*(.+)$")


def parse_transcript(text: str) -> list[dict]:
    """Splits "Nome: fala" lines (optionally starting with a [mm:ss] time) into turns.
    Lines without a speaker are appended to the previous turn."""
    turns: list[dict] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = _LINE.match(line)
        if match and not match.group(2).strip().isdigit():
            turns.append({"time": match.group(1) or "", "speaker": match.group(2).strip(), "text": match.group(3).strip()})
        elif turns:
            turns[-1]["text"] = f"{turns[-1]['text']} {line}"
        else:
            turns.append({"time": "", "speaker": "", "text": line})
    return turns


def seller_talk_share(text: str, seller: str) -> int | None:
    """Percent of spoken characters that belong to the seller, or None when the
    transcript has no clear speakers or the seller can't be found."""
    seller_key = (seller or "").strip().lower()
    if not seller_key:
        return None
    totals: dict[str, int] = {}
    for turn in parse_transcript(text):
        if turn["speaker"]:
            key = turn["speaker"].lower()
            totals[key] = totals.get(key, 0) + len(turn["text"])
    if len(totals) < 2:
        return None
    seller_chars = sum(v for k, v in totals.items() if k == seller_key or k.startswith(seller_key) or seller_key.startswith(k))
    total = sum(totals.values())
    if not seller_chars or not total:
        return None
    return round(100 * seller_chars / total)


def _product_block(product: dict | None) -> str:
    if not product:
        return "Nenhum produto cadastrado foi escolhido. Avalie a venda pelo que aparece na transcrição."
    fields = [
        ("Produto", product.get("name")),
        ("Preço e condições", product.get("price")),
        ("Para quem é", product.get("audience")),
        ("Promessa", product.get("promise")),
        ("Garantia", product.get("guarantee")),
        ("Provas e casos que o vendedor pode citar", product.get("proof")),
        ("Objeções comuns", product.get("common_objections")),
    ]
    return "\n".join(f"- {label}: {value.strip()}" for label, value in fields if value and value.strip())


def _rubric_block(rubric: dict) -> str:
    lines = []
    for pillar in rubric["pillars"]:
        lines.append(f"Pilar {pillar['key']} = {pillar['name']}")
        for criterion in pillar["criteria"]:
            description = f": {criterion['description']}" if criterion.get("description") else ""
            lines.append(f"  - {criterion['name']}{description}")
    return "\n".join(lines)


def build_prompt(rubric: dict, product: dict | None, transcript: str) -> str:
    pillars_shape = ", ".join(
        '{"key": "%s", "criteria": [%s]}' % (
            p["key"],
            ", ".join('{"name": "%s", "score": 0, "evidence": "..."}' % c["name"].replace('"', "'") for c in p["criteria"]),
        )
        for p in rubric["pillars"]
    )
    return f"""Você vai avaliar uma call de vendas para o gestor e o vendedor.

RUBRICA ({rubric.get('name') or 'da empresa'}). Dê nota de 0 a 10 para cada critério, só com base na transcrição:
{_rubric_block(rubric)}

PRODUTO VENDIDO:
{_product_block(product)}

TRANSCRIÇÃO:
{transcript}

Regras:
- Use só o que está na transcrição. Se algo não aparece, diga isso e dê nota baixa ao critério.
- Em "quote", copie um trecho curto e exato da transcrição (até 15 palavras). Em "time", o horário da fala se a transcrição tiver, senão "".
- Em "say_instead" e "better", escreva frases que o vendedor pode falar, em português natural.
- "follow_up_message": WhatsApp curto, humano e pouco comercial, do vendedor para o cliente, retomando algo que o cliente disse.
- "seller_name": o nome do vendedor exatamente como aparece como falante na transcrição, ou "".
- Não calcule médias: as notas dos pilares e a geral são calculadas pelo sistema.

Retorne exatamente este JSON:
{{
  "headline": "frase curta que resume a call, até 12 palavras",
  "verdict": "2 frases: onde a venda está e por quê",
  "seller_name": "",
  "client_wants": "o que o cliente quer, com as palavras dele",
  "blockers": "o que trava a compra",
  "interest_level": "alto|médio|baixo|incerto",
  "interest_reason": "evidência concreta",
  "close_risk": "alto|médio|baixo",
  "close_risk_reason": "por que, e o que fazer em quanto tempo",
  "strengths": [{{"text": "ponto forte", "quote": "", "time": ""}}],
  "blind_spots": ["1 a 3 pontos cegos"],
  "pillars": [{pillars_shape}],
  "objections": [{{"objection": "nome curto", "quote": "", "time": "", "how_handled": "o que o vendedor fez", "handling": "bem|parcial|mal|não tratada", "better": "o que funcionaria melhor"}}],
  "improvements": [{{"title": "o que melhorar", "quote": "", "time": "", "what_happened": "o que aconteceu", "say_instead": "frase pronta"}}],
  "follow_up_message": "",
  "crm_note": {{"context": "", "interpretation": "", "action": "", "next_step": "", "due": "quando fazer"}},
  "manager_note": "o que o gestor deve treinar com este vendedor, em 1 ou 2 frases"
}}
Use listas vazias quando não houver evidência."""
