Stage135 Specification  
## SPHINCS+ Signed Rekey / Fallback with Verification & Fuzz Validation

MIT License © 2025 Motohiro Suzuki

---

## 1. Purpose（目的）

Stage135 は、QSP（Quantum-Safe Protocol）において **SPHINCS+ 実署名を正式に有効化**し、  
以下を「実装・検証・耐性評価」まで含めて完成させる段階である。

- SPHINCS+ による **実署名付き Rekey**
- 署名付き **Fallback（鍵切替）**
- 署名検証失敗時の **安全な挙動**
- **fuzz × 署名** による耐攻撃性検証

本段階は「暗号が強いか」ではなく、  
**壊れた時にどう振る舞うかを保証する段階**である。

---

## 2. Threat Model（想定脅威）

Stage135 では以下を脅威として明示的に扱う。

- 攻撃者が Rekey / Fallback フレームを改ざん
- 署名付きフレームの一部破損・切断・再送
- 無効署名・偽署名・署名アルゴリズム不一致
- fuzz によるランダム破壊入力

重要：
> **署名が失敗した場合、通信は「続行しない」ことが正解である**

---

## 3. Cryptographic Components（使用要素）

### 3.1 Signature

- Algorithm: **SPHINCS+**
- Mode: NIST standardized parameter set
- Usage:
  - Rekey フレーム署名
  - Fallback フレーム署名

※ 鍵交換・暗号化とは独立した「制御プレーンの信頼性保証」

---

### 3.2 Key Material Flow（鍵の役割分離）

| 要素 | 役割 |
|----|----|
| QKD | 乱数品質の高い秘密鍵ソース |
| PQC | 公開鍵暗号による耐量子鍵共有 |
| AES | 高速データ暗号 |
| SPHINCS+ | **制御イベント（Rekey / Fallback）の正当性保証** |

---

## 4. Protocol Extensions（プロトコル拡張）

### 4.1 New Frame Types

```text
REKEY_SIGNED
FALLBACK_SIGNED
4.2 REKEY_SIGNED Frame
text
コードをコピーする
{
  frame_type: REKEY_SIGNED
  epoch_next: uint64
  key_material_hash: bytes32
  sig_alg: "SPHINCS+"
  signature: bytes
}
処理ルール
署名検証

成功 → epoch 更新 + 新鍵有効化

失敗 → 即座にセッション中断

4.3 FALLBACK_SIGNED Frame
text
コードをコピーする
{
  frame_type: FALLBACK_SIGNED
  fallback_reason: enum
  fallback_mode: enum
  epoch_next: uint64
  signature: bytes
}
fallback_reason 例
key_exhausted

qkd_unavailable

pqc_error

manual

5. Signature Verification Rules（署名検証ルール）
署名は 必ずフレーム全体に対して検証

フィールド欠損 = 即失敗

未知アルゴリズム = 即失敗

再利用署名（replay） = 即失敗

6. Failure Behavior（失敗時の挙動）
状態	挙動
Rekey 署名失敗	セッション即クローズ
Fallback 署名失敗	セッション即クローズ
fuzz 入力	ログ記録後に安全終了
部分破損	無視せず「拒否」

重要：

Stage135 では「沈黙」より「拒否」を優先する

7. Fuzz × Signature Validation
7.1 Fuzz 対象
signature 長

signature 内容

フレーム境界

epoch 異常値

アルゴリズム識別子

7.2 Expected Result
サーバークラッシュ なし

未定義動作 なし

常にログが残る

セッションは確実に終了

8. Security Properties Achieved
Rekey / Fallback の 完全性

攻撃者による鍵切替の防止

量子時代を想定した制御信頼性

「壊れても安全」な通信設計

9. Non-Goals（本段階でやらないこと）
鍵サイズ最適化

高速化チューニング

ハードウェア実装

10. Stage135 Completion Criteria（完了条件）
SPHINCS+ 実署名が有効

Rekey / Fallback が署名必須

fuzz テストで異常終了ゼロ

ログで挙動が追跡可能

11. Positioning
Stage135 は
研究 → プロトコル設計 → 実運用直前
への明確な分水嶺である。

「量子耐性を語る」のではなく、
量子耐性を“運用できる形”にした段階である。