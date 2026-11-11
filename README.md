# tello_edu

Tello EDU ドローンのビジョン付き自動バトル用 Python パッケージです。競技設定では RC 最大速度 100 を維持しつつ、`RcSmoother`・`HeightStabilizer`・drokatu v2 由来の `flight_guard` / `motion_budget` / センサー codec で安定性を確保します。

## セットアップ

```powershell
cd C:\Users\JPsar\Downloads\tello
C:\Users\JPsar\Downloads\tello\.venv\Scripts\python.exe -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\pip install -e .
```

## コマンド

| コマンド | 説明 |
|----------|------|
| `python -m tello_edu build` | インポート・設定・ユニットテスト・自動バトル dry-run |
| `python -m tello_edu gui` | 直接接続、操縦、単独バトル |

PC を機体の Wi-Fi（`TELLO-xxxxxx`）に接続し、アドレス `192.168.10.1` で接続します。バトルは相手PCと通信せず、このPCのカメラだけで色を追います。実機では「危険を了解」にチェックしてから「バトル開始」を押します。
| `python -m tello_edu status` | 設定概要（`max_speed` など） |
| `python -m tello_edu fly hover` | ホバリング（既定はシミュレーション） |
| `python -m tello_edu fly square` | 正方形飛行 |
| `python -m tello_edu battle auto --real --marker green --preview --accept-risk` | 実機カメラで相手を追い、見えたら前進 RC 100 |
| `python -m tello_edu battle opponent` | 検出器設定確認 |
| `python -m tello_edu battle calibrate` | HSV キャリブレーション |
| `python -m tello_edu battle player` | プレイヤーモード（拡張用） |

実機接続時は各コマンドに `--real` を付け、Tello Wi‑Fi（通常 `192.168.10.1`）に接続してください。

## テスト

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

## drokatu v2 との関係

CoDrone コースパッケージ drokatu v2.0 の **adapter/codec**、**model/sensors**、**control/step**、**model/closed_loop** から着想を得たモジュールを `tello_edu/battle/` に実装しています。対応表は [docs/DROKATU_V2_INSPIRATION.md](docs/DROKATU_V2_INSPIRATION.md) を参照してください。

## 設定

`config/battle_settings.yaml` の `competition.max_speed` は **100** 固定（競技ルール）です。
