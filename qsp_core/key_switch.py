# --- Stage135 compatibility shim ---
# MIT License © 2025 Motohiro Suzuki

def choose_key_material(epoch: int):
    """
    Stage135: API層が呼ぶ「鍵素材の選択」インターフェース。

    いまはまず ImportError を潰してプロトコル全体を動かすための
    最小実装（互換レイヤ）です。

    今後、この中身を
    - PQC / QKD 実鍵の切替
    - PQC+QKD+AES（三位一体）の材料選定
    - SPHINCS+ 署名付きフォールバック判断
    へ拡張していきます。
    """
    # 最低限：現時点では呼ばれても壊れない値を返す
    return {"epoch": int(epoch), "selected": "demo"}
