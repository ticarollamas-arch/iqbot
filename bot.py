#!/usr/bin/env python3
"""
IQ Bot Conservador — Cyber Hunter Lab
Usa a biblioteca https://github.com/lukefeix/iqoptionapi

Filosofia: paciência e proteção de capital.
- Começa SEMPRE na conta de treino (PRACTICE).
- Conta REAL só com --real E digitando a confirmação.
- Valor fixo por entrada. SEM martingale (nunca dobra depois de perder).
- Para sozinho no stop loss, no stop win, no limite de entradas
  ou depois de 2 perdas seguidas.
- Explica no terminal o motivo de cada decisão.

Leve para Termux: só biblioteca padrão + iqoptionapi (sem pandas/numpy).
"""
import argparse
import getpass
import os
import sys
import time
from datetime import datetime

try:
    from iqoptionapi.stable_api import IQ_Option
except ImportError:
    print("Biblioteca não instalada. Rode: bash instalar.sh")
    sys.exit(1)


# ===================== CONFIGURAÇÃO =====================
CONFIG = {
    "ativo": "EURUSD-OTC",      # fim de semana: -OTC; dia útil pode usar EURUSD
    "valor_entrada": 2.0,        # valor FIXO por entrada
    "expiracao_min": 5,          # 1 a 5 minutos (5 = menos ruído)
    "vela_seg": 60,              # velas de 1 minuto
    "ema_rapida": 9,
    "ema_lenta": 21,
    "rsi_periodo": 14,
    "max_entradas": 5,           # por sessão
    "stop_loss": 6.0,            # para se perder isso na sessão
    "stop_win": 4.0,             # para se ganhar isso na sessão
    "max_perdas_seguidas": 2,
    "espera_entre_analises": 60, # segundos
}
# ========================================================


def log(msg):
    linha = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(linha, flush=True)
    with open("historico.log", "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def ema(valores, periodo):
    k = 2 / (periodo + 1)
    e = sum(valores[:periodo]) / periodo
    saida = [e]
    for v in valores[periodo:]:
        e = v * k + e * (1 - k)
        saida.append(e)
    return saida


def rsi(valores, periodo):
    ganhos, perdas = [], []
    for i in range(1, len(valores)):
        d = valores[i] - valores[i - 1]
        ganhos.append(max(d, 0))
        perdas.append(max(-d, 0))
    mg = sum(ganhos[:periodo]) / periodo
    mp = sum(perdas[:periodo]) / periodo
    for i in range(periodo, len(ganhos)):
        mg = (mg * (periodo - 1) + ganhos[i]) / periodo
        mp = (mp * (periodo - 1) + perdas[i]) / periodo
    if mp == 0:
        return 100.0
    return 100 - 100 / (1 + mg / mp)


def analisar(fechamentos, cfg):
    """Retorna ('call'|'put'|None, explicação)."""
    rap = ema(fechamentos, cfg["ema_rapida"])
    len_ = ema(fechamentos, cfg["ema_lenta"])
    r = rsi(fechamentos, cfg["rsi_periodo"])
    rap_ag, rap_ant = rap[-1], rap[-2]
    len_ag, len_ant = len_[-1], len_[-2]

    cruzou_alta = rap_ant <= len_ant and rap_ag > len_ag
    cruzou_baixa = rap_ant >= len_ant and rap_ag < len_ag
    info = f"EMA{cfg['ema_rapida']}={rap_ag:.5f} EMA{cfg['ema_lenta']}={len_ag:.5f} RSI={r:.1f}"

    if cruzou_alta and 50 < r < 70:
        return "call", f"{info} → média rápida cruzou pra CIMA e RSI confirma força sem estar esticado"
    if cruzou_baixa and 30 < r < 50:
        return "put", f"{info} → média rápida cruzou pra BAIXO e RSI confirma fraqueza sem estar esticado"
    if cruzou_alta or cruzou_baixa:
        return None, f"{info} → houve cruzamento, mas o RSI não confirmou. Fico de fora."
    return None, f"{info} → sem cruzamento. Paciência, sem entrada."


def conectar(email, senha):
    api = IQ_Option(email, senha)
    ok, motivo = api.connect()
    if not ok and motivo and "2FA" in str(motivo).upper() and hasattr(api, "connect_2fa"):
        codigo = input("Código 2FA (SMS/app): ").strip()
        ok, motivo = api.connect_2fa(codigo)
    if not ok:
        log(f"Falha no login: {motivo}")
        sys.exit(1)
    return api


def main():
    p = argparse.ArgumentParser(description="Robô conservador IQ Option")
    p.add_argument("--real", action="store_true", help="usar conta REAL (pede confirmação)")
    p.add_argument("--simular", action="store_true", help="só analisa, não envia ordens")
    args = p.parse_args()
    cfg = CONFIG

    conta = "PRACTICE"
    if args.real:
        print("\n⚠️  CONTA REAL: dinheiro de verdade pode ser perdido.")
        print(f"   Perda máxima nesta sessão: {cfg['stop_loss']:.2f}")
        if input('Digite exatamente  EU ACEITO PERDER  para continuar: ').strip() != "EU ACEITO PERDER":
            print("Cancelado. Voltando para PRACTICE.")
        else:
            conta = "REAL"

    email = os.environ.get("IQ_EMAIL") or input("E-mail IQ Option: ").strip()
    senha = os.environ.get("IQ_SENHA") or getpass.getpass("Senha (não aparece): ")

    api = conectar(email, senha)
    api.change_balance(conta)
    saldo_inicial = api.get_balance()
    log(f"Conectado. Conta={conta} Saldo={saldo_inicial:.2f} Ativo={cfg['ativo']}")
    if args.simular:
        log("Modo SIMULAR: nenhuma ordem será enviada.")

    resultado, entradas, perdas_seguidas = 0.0, 0, 0
    precisa = cfg["ema_lenta"] + cfg["rsi_periodo"] + 30

    try:
        while True:
            # ---- travas de segurança ----
            if resultado <= -cfg["stop_loss"]:
                log(f"STOP LOSS atingido ({resultado:.2f}). Encerrando para proteger o capital.")
                break
            if resultado >= cfg["stop_win"]:
                log(f"STOP WIN atingido (+{resultado:.2f}). Meta do dia batida, encerrando.")
                break
            if entradas >= cfg["max_entradas"]:
                log("Limite de entradas da sessão atingido. Encerrando.")
                break
            if perdas_seguidas >= cfg["max_perdas_seguidas"]:
                log(f"{perdas_seguidas} perdas seguidas: o mercado não está a favor. Encerrando.")
                break

            if hasattr(api, "check_connect") and not api.check_connect():
                log("Conexão caiu, reconectando...")
                api = conectar(email, senha)
                api.change_balance(conta)

            velas = api.get_candles(cfg["ativo"], cfg["vela_seg"], precisa, time.time())
            if not velas or len(velas) < precisa:
                log("Não recebi velas suficientes. Tentando de novo em breve.")
                time.sleep(cfg["espera_entre_analises"])
                continue
            fechamentos = [v["close"] for v in velas]
            direcao, motivo = analisar(fechamentos, cfg)
            log(motivo)

            if direcao and not args.simular:
                ok, ordem_id = api.buy(cfg["valor_entrada"], cfg["ativo"], direcao, cfg["expiracao_min"])
                if not ok:
                    log(f"Ordem recusada pela corretora: {ordem_id}")
                else:
                    entradas += 1
                    log(f"Entrada #{entradas}: {direcao.upper()} {cfg['valor_entrada']:.2f} — aguardando {cfg['expiracao_min']} min")
                    lucro = api.check_win_v3(ordem_id)
                    lucro = float(lucro or 0)
                    resultado += lucro
                    perdas_seguidas = perdas_seguidas + 1 if lucro < 0 else 0
                    status = "WIN" if lucro > 0 else ("EMPATE" if lucro == 0 else "LOSS")
                    log(f"{status} {lucro:+.2f} | Sessão: {resultado:+.2f} | Perdas seguidas: {perdas_seguidas}")
                    continue  # reanalisa logo após o resultado
            elif direcao:
                log(f"(simulação) Entraria {direcao.upper()}.")

            time.sleep(cfg["espera_entre_analises"])
    except KeyboardInterrupt:
        log("Parado por você (Ctrl+C).")

    log(f"Fim. Entradas={entradas} Resultado da sessão={resultado:+.2f} Saldo={api.get_balance():.2f}")


if __name__ == "__main__":
    main()
