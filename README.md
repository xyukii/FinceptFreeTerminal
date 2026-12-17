# FinceptFreeTerminal

<div align="center">

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-C06524)](LICENSE)
[![C++20](https://img.shields.io/badge/C%2B%2B-20-00599C?logo=cplusplus)](https://isocpp.org/)
[![Qt6](https://img.shields.io/badge/Qt-6.8-41CD52?logo=qt&logoColor=white)](https://www.qt.io/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)

### **100% Free & Open-Source Financial Research Terminal — Zero Subscriptions, Zero Credits, Local & BYOK.**

Native C++20 · Qt6 · Embedded Python Analytics · Cross-Platform (Windows, Linux, macOS)

</div>

---

## About

**FinceptFreeTerminal** is a 100% free and open-source community edition (licensed under **AGPL-3.0**) forked from [`Fincept-Corporation/FinceptTerminal`](https://github.com/Fincept-Corporation/FinceptTerminal).

This edition removes reliance on paid cloud credits and subscription tiers by routing AI and market/macro data to **free, public, and Bring-Your-Own-Key (BYOK)** sources running directly on your machine:

- **AI via OpenRouter (`:free` by default):**
  - All AI chat, routing fallbacks, and News Article Analysis automatically route through **OpenRouter** (defaulting to `openrouter/free` with `:free` models prioritized in the model picker) or any BYOK provider you configure in **Settings → LLM Configuration** (OpenRouter, OpenAI, Anthropic, Gemini, Groq, DeepSeek, Ollama).
- **Free & Key-Free Market, Macro, and Calendar Data:**
  - **Equities, Options & Charts:** Local `yfinance` & Yahoo Finance feeds.
  - **Rates & Yield Curves:** U.S. Treasury daily par yield curve CSV & ECB SDMX AAA yield curve API.
  - **Volatility:** Cboe daily index CSVs (`VIX9D`, `VIX`, `VIX3M`, `VIX6M`).
  - **Crypto Overview & Trending:** CoinGecko public API.
  - **Calendars & Macro Events:** Forex Factory weekly economic calendar + `yfinance` earnings & splits, alongside built-in connectors for **FRED**, **World Bank**, **IMF**, **ECB**, **BIS**, and **DBnomics**.

---

## Features

- **Analytics:** DCF, portfolio optimization, VaR/Sharpe, derivatives pricing, fixed income, alternatives, and an 18-module QuantLib suite.
- **AI & Agents:** Multi-agent research, news sentiment & risk analysis, portfolio insights, and AI Quant Lab powered by your own OpenRouter / BYOK keys.
- **Data Connectors:** Yahoo Finance (`yfinance`), U.S. Treasury, ECB, CoinGecko, Cboe, Forex Factory, FRED, IMF, World Bank, DBnomics, AkShare, and broker integrations.
- **Trading & Automation:** Paper-trading engine, broker integrations, visual node editor, and MCP tools.

---

## Download & Build

### Prebuilt Artifacts (GitHub Actions)
Check the [**Actions**](../../actions/workflows/build-cpp.yml) tab (`Build Qt Terminal - All Platforms`) for automated builds on:
- **Windows x64** (`FinceptTerminal-Windows-x64`)
- **Linux x64** (`FinceptTerminal-Linux-x64`)
- **macOS Apple Silicon** (`FinceptTerminal-macOS-arm64`)

### Build from Source
- **Linux / macOS:**
  ```bash
  git clone https://github.com/xyukii/FinceptFreeTerminal.git
  cd FinceptFreeTerminal
  ./setup.sh
  ```
- **Windows & Manual Builds:**
  See [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) for the pinned toolchain (**CMake 3.27.7 · Ninja 1.11.1 · Qt 6.8.3 · Python 3.11.9**) and step-by-step instructions.

---

## Data Sources & Terms

All market, economic, and news data is fetched **directly on your machine** from public or user-configured sources. Each upstream provider's terms of service apply to data you retrieve with it.

---

## License & Attribution

Licensed under **AGPL-3.0-or-later** — see [LICENSE](LICENSE) for full terms.

- Upstream project: [`Fincept-Corporation/FinceptTerminal`](https://github.com/Fincept-Corporation/FinceptTerminal) (© 2025–2026 Fincept Corporation, AGPL-3.0).
- Under AGPL-3.0, if you distribute a modified build or run it as a network service for others, you must make the corresponding source code available under the same license.
