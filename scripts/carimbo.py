#!/usr/bin/env python3
"""Controle de frescor das coletas (só biblioteca padrão).

  python scripts/carimbo.py precisa   -> escreve <módulo>=true/false (precisa rodar agora?) no GITHUB_OUTPUT
  python scripts/carimbo.py ok cnes agua ...  -> grava a data/hora de agora para cada módulo

Arquivo: public/data/coleta.json  {"modulos": {"focos": "2026-12-09T20:05:56+00:00", ...}}
O app lê esse arquivo para mostrar "atualizado em" e avisar quando um módulo está atrasado.
"""
import json, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ARQ = Path(__file__).resolve().parent.parent / "public" / "data" / "coleta.json"
RAPIDAS: list[str] = ["focos"]
LENTAS: list[str] = []
BRT = timezone(timedelta(hours=-4))  # Mato Grosso


def ler() -> dict:
    try:
        return json.loads(ARQ.read_text(encoding="utf-8"))
    except Exception:
        return {"modulos": {}}


def idade_h(d: dict, ids: list[str]) -> float:
    """horas desde a coleta mais antiga do grupo (infinito se faltar algum)"""
    agora = datetime.now(timezone.utc)
    pior = 0.0
    for i in ids:
        t = d["modulos"].get(i)
        if not t:
            return float("inf")
        pior = max(pior, (agora - datetime.fromisoformat(t)).total_seconds() / 3600)
    return pior


def saida(chave: str, valor: bool) -> None:
    linha = f"{chave}={'true' if valor else 'false'}"
    print(linha)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(linha + "\n")


def main() -> int:
    if len(sys.argv) < 2:
        return 2
    d = ler()
    if sys.argv[1] == "precisa":
        manual = os.environ.get("FORCAR") == "true"          # "Run workflow" com a caixa "forçar" marcada: roda tudo
        agora = datetime.now(timezone.utc)
        hoje = agora.astimezone(BRT)
        segunda = (hoje - timedelta(days=hoje.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        for i in RAPIDAS:   # a cada 5 horas, no máximo (até 3 vezes por dia)
            saida(i, manual or idade_h(d, [i]) > 5)
        for i in LENTAS:    # uma vez por semana, a partir da segunda; se falhar, tenta de novo nos horários seguintes
            t = d["modulos"].get(i)
            saida(i, manual or not t or datetime.fromisoformat(t) < segunda.astimezone(timezone.utc))
        return 0
    if sys.argv[1] == "ok":
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for i in sys.argv[2:]:
            d["modulos"][i] = agora
        ARQ.parent.mkdir(parents=True, exist_ok=True)
        ARQ.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
