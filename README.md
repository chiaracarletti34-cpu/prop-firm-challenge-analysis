# Prop Firm Challenge Analysis

Una strategia sistematica con una buona gestione del rischio riesce a superare la challenge di una prop firm retail?

Progetto in Python che riprende l'analisi empirica della mia tesi triennale in Economia Aziendale (Università degli Studi di Perugia, 2026) sulle prop firm retail:

- **Backtest** di una strategia SMA 14/28 crossover su XAU/USD, con le regole di una challenge (stop loss 1%, take profit 3%, perdita giornaliera massima 5%, drawdown massimo 10%, target +10%)
- **Simulazione Monte Carlo** della probabilità di superare la challenge al variare di win rate e rapporto rischio/rendimento

> 🚧 Progetto in costruzione.

## Struttura

```
src/         codice Python
data/        dati dei prezzi (scaricati dal codice)
notebooks/   analisi con grafici e commenti
results/     grafici e tabelle finali
```

## Installazione

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```
