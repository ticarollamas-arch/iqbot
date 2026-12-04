# IQ Bot Conservador (Termux)

## Instalar
```bash
termux-setup-storage
cd ~/storage/downloads && unzip iqbot.zip && cd iqbot
bash instalar.sh
```

## Usar (nesta ordem)
1. `python bot.py --simular` → só analisa e explica, não envia ordem.
2. `python bot.py` → opera sozinho na conta de TREINO (PRACTICE).
3. `python bot.py --real` → só depois de semanas de treino com resultado positivo. Pede confirmação escrita.

Parar a qualquer momento: **Ctrl+C**. Tudo fica salvo em `historico.log`.

## Login sem digitar toda vez (opcional)
```bash
export IQ_EMAIL="seu@email.com"
export IQ_SENHA="suasenha"
```
Nunca coloque a senha dentro do código nem suba no GitHub.

## Estratégia
- Velas de 1 min, expiração de 5 min.
- Entra só quando a EMA 9 cruza a EMA 21 **e** o RSI 14 confirma (sem estar sobrecomprado/sobrevendido).
- Valor fixo, **sem martingale**.

## Travas (edite no topo do bot.py, em CONFIG)
| Trava | Padrão |
|---|---|
| Valor por entrada | 2,00 |
| Stop loss da sessão | 6,00 |
| Stop win da sessão | 4,00 |
| Máx. entradas | 5 |
| Perdas seguidas p/ parar | 2 |

## Avisos
- Biblioteca não oficial: pode quebrar quando a IQ Option muda o site, e usar robô pode violar os termos e levar ao bloqueio da conta.
- A CVM emitiu stop order contra a oferta da IQ Option no Brasil.
- Nenhuma estratégia garante lucro. Se no treino não for consistentemente positivo, não vá para o real.
