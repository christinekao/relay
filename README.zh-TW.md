# Relay

**[下載 Relay v0.1.0（ZIP）](https://github.com/christinekao/relay/releases/download/v0.1.0/relay-0.1.0.zip)** · [SHA-256](https://github.com/christinekao/relay/releases/download/v0.1.0/relay-0.1.0.zip.sha256) · [English](README.md) · [架構與資料流](docs/product/architecture/CURRENT_ARCHITECTURE.md) · [使用權利](LICENSE)

**換個 AI 接手，先確認「上次測試過了」還算不算數。**

前一個對話修好「滿 50 元免運」，測試也通過了。後來有人把 `>=` 改回 `>`，卻沒 commit。
下一個 AI 看到的 commit 和交接摘要都沒變。Relay 會指出哪個檔案已經變了。

![免運測試通過後，shipping.py 又被修改，讀取交接時狀態變成 STALE](docs/product/relay-demo.gif)

Relay 在同一個 Git 工作樹保存目標、試過的方法、下一步和一項檢查結果。下次接手時，它會重新比對 HEAD 和指定檔案。
命令列工具需要 Git 和 Python 3.7 以上，適用於 macOS 或 Linux。無需安裝 Python 套件或提供 API 金鑰。

**免費供非商用使用。** 個人學習、興趣專案和非商業研究可免費下載、安裝與執行。禁止用於營利企業內部作業、付費接案、商業產品開發或轉售。請分享本專案連結，其他用途須另取得書面許可。詳見 [Relay 非商用授權](LICENSE)。

## 先試一次

解壓縮後，在含有 `scripts/` 的 Relay 資料夾執行

```sh
python3 scripts/demo
```

程式會在暫存專案中印出 **PASS**，接著顯示 **STALE** 和 `Changed since save: shipping.py`，不會改到你的工作專案。

<details>
<summary>靜態流程圖</summary>

![Relay 在交接時辨認已過期的免運測試結果](docs/product/architecture/diagrams/relay.zh-TW.svg)

</details>

## 安裝到工作專案

在 Relay 資料夾執行下列指令。把路徑換成你信任的 Git 專案根目錄，專案至少要有一筆 commit。

```sh
python3 scripts/install "/path/to/your/project"
```

安裝後，在工作專案開新對話。兩次對話都要使用同一個工作樹。以下指令輸入在 AI 對話框裡。

| 工具 | 結束前儲存 | 下次接手 |
|---|---|---|
| Claude Code | `/relay save` | `/relay resume` |
| Codex CLI 或 IDE | `$relay save` | `$relay resume` |

接近任務結束時再儲存，讓 AI 有足夠的上下文。也可以說清楚要檢查什麼，例如 `$relay save 納入 shipping.py 和 check.py，執行 python3 check.py`。
[Skill](skills/relay/SKILL.md) 會請 AI 整理交接內容，只用已授權、可重複執行的檢查。若沒有適當檢查，狀態是 **UNVERIFIED**。批准前先確認指令內容。接手時會看到檢查結果和建議的下一步。

**雙向交接已實測。** 在 macOS 的同一個合成 Git 工作樹，Claude Code 2.1.358 儲存通過的檢查。改動檔案但未 commit 後，Codex CLI 0.180.0 讀回同一任務編號，指出 `shipping.py` 已變動並回報 **STALE**。反向由 Codex 儲存另一筆任務，Claude 讀回新編號和 **PASS**。兩次讀取都沒改寫交接單或重跑檢查。

**如果 AI 工具在執行 Relay 前停下來**

- 本次測試中，Claude Code 無法使用環境預選的模型。使用同一訂閱執行 `claude --model sonnet` 後成功。請選擇帳號可用的模型，這個選項只影響該次啟動。
- 儲存需要寫入目前工作樹的 Git 內部資料。本次 Codex 非互動測試僅在拋棄式專案中明確開放該目錄寫入。正式專案請先核對指令，只核准必要的儲存操作。若無法授權，可用下方的命令列步驟。讀取交接只需要讀取權限。

**安裝會動到哪些檔案？** 安裝程式會在目標專案的 `.agents/skills/relay/` 和 `.claude/skills/relay/` 各放入 `SKILL.md` 與 `scripts/relay.py`。這些檔案可能出現在 Git 狀態中，未獲散布許可請留在本機。安裝不改全域設定，內容相同可重複安裝。遇到衝突檔案或符號連結會停止。

**移除或升級。** 請先備份並處理自己改過的檔案，再用原版本執行移除。交接單和其他檔案會保留。升級時再執行新版本的安裝指令。

```sh
python3 scripts/install "/path/to/your/project" --uninstall
```

## 直接用命令列

若 AI 工具未辨識 Skill、無權寫入 Git 資料或需要登入，也能在終端機存取同一張交接單。找不到交接單時，先確認工作樹與儲存結果。其他 clone、工作樹或雲端對話看不到這份本機紀錄。

**1. 記下工具位置。** 只需要 [relay.py](src/relay.py) 這個檔案。在工具集根目錄執行

```sh
relay="$PWD/src/relay.py"
```

**2. 留下交接。** 在同一個終端機切到工作專案的 Git 根目錄。專案至少要有一筆 commit。把下例換成自己的檔案、任務和可信任的測試指令。建議把測試檔也列入，`--run` 要放最後。

```sh
python3 "$relay" save shipping.py check.py \
  --goal '滿 50 元免運' \
  --tried '用 > 會漏掉剛好 50 元的訂單，已改用 >=。' \
  --next '補上 49 元的測試。' \
  --run python3 check.py
```

**3. 讀取交接。** 在同一工作樹根目錄執行。新終端機請將 `"$relay"` 換成 `src/relay.py` 的完整路徑。

```sh
python3 "$relay" resume
```

## 如何判讀

| 結果 | 結束碼 | 意義 |
|---|---:|---|
| PASS | 0 | 上次指令回傳 0，指定檔案內容與 HEAD 相符。 |
| FAIL | 1 | 上次指令失敗，交接單保留原始結束碼。 |
| STALE | 2 | HEAD 或指定檔案有變動，或檔案已刪除、無法讀取。先檢查差異。 |
| UNVERIFIED | 3 | 沒有執行檢查，仍需驗證。 |
| Error | 4 | 無法儲存或讀取。原本的交接單可能仍在。 |

## 使用邊界

- 每個 Git 工作樹只保留一張交接單。用 `git rev-parse --git-path relay.json` 找到它。儲存成功就會取代前一張，測試失敗也會記錄。一次只讓一個人或 Agent 寫入。一般 clone 不會帶走交接單。
- 只比對 HEAD 和指定的一般檔案內容。請使用相對路徑，納入關鍵依賴。未列出的檔案、權限、環境變動，以及兩次比對之間改動又還原的內容都可能漏掉。PASS 也不能證明 49 元的情境已經測過。
- 本機 JSON 以明文保存筆記、路徑、內容摘要值、commit、指令參數和結果。請勿填入機密。測試輸出只送到終端機。Relay 本身不連網，指定的指令可能會。請在可信任的專案中使用，能修改檔案的人也能修改交接單。
- CLI 不讀取對話紀錄。讀取交接時不會重跑測試。使用 AI 工具時，工具可能將讀到的內容傳給服務商。

## Agent Harness 架構構想

這個版本提供 Relay。圖中的任務分派、執行與回饋涵蓋既有工作方式、獨立原型和規劃中的工具。

![Agent Harness 的四層構想涵蓋分派與權限、任務執行、交接與驗證、觀察與改善。](docs/product/architecture/diagrams/agent-harness.zh-TW.svg)

[程式碼](src/relay.py) · [測試案例](tests/test_relay.py) · [示範程式](scripts/demo)
