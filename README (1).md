# YOLO Segmentation Labeler

**Made by Anti-Gravity** 🚀

PyQt5 기반의 YOLO Segmentation 라벨링 도구입니다.

## 📦 설치

```bash
pip install -r requirements.txt
```

## 🚀 실행

```bash
python labeler.py
```

## 🎮 사용법

### 기본 워크플로우

1. **클래스 추가**: 오른쪽 패널에서 `+ Add` 버튼으로 클래스 추가 (예: person, helmet, head)
2. **폴더 열기**: `Open Dir` 버튼으로 이미지 폴더 선택
3. **클래스 선택**: 오른쪽 클래스 목록에서 라벨할 클래스 클릭
4. **폴리곤 그리기**: `Create Polygon` 클릭 후 객체 윤곽 따라 점 찍기
5. **폴리곤 완성**: 마우스 우클릭 (최소 3점 필요)
6. **저장**: `Save` 버튼 또는 Ctrl+S

### 단축키

| 키 | 기능 |
|---|---|
| `Ctrl+O` | 이미지 열기 |
| `Ctrl+S` | 저장 |
| `A` | 이전 이미지 |
| `D` | 다음 이미지 |
| `W` | 그리기 모드 토글 |
| `E` | 편집 모드 토글 |
| `Delete` | 선택된 폴리곤 삭제 |
| `Ctrl+Z` | 마지막 점 취소 |
| `Esc` | 그리기 취소 |
| `마우스 휠` | 줌 인/아웃 |

### 편집 모드

- 폴리곤 클릭: 선택
- 꼭짓점 드래그: 위치 수정
- Delete 키: 선택된 폴리곤 삭제

## 📁 출력 형식

YOLO Segmentation 형식 (.txt):

```
<class_id> <x1> <y1> <x2> <y2> <x3> <y3> ...
```

- 모든 좌표는 0~1 사이로 정규화됨
- 각 라인이 하나의 폴리곤

예시:
```
0 0.123 0.456 0.234 0.567 0.345 0.678 0.456 0.789
1 0.500 0.300 0.600 0.350 0.550 0.450
```

## 📂 권장 폴더 구조

```
my_dataset/
├── images/
│   ├── train/
│   │   ├── img001.jpg
│   │   └── ...
│   └── val/
│       └── ...
└── labels/           ← 자동 생성됨
    ├── train/
    │   ├── img001.txt
    │   └── ...
    └── val/
        └── ...
```

## 🎯 YOLO 학습

라벨링 완료 후:

```python
from ultralytics import YOLO

model = YOLO("yolov8n-seg.pt")
model.train(
    data="data.yaml",
    epochs=100,
    imgsz=640
)
```

## 💡 팁

- 이미지 넘기면 자동 저장됩니다
- 클래스 설정은 `labeler_config.json`에 저장됩니다
- 라벨 완료된 이미지는 목록에서 초록색으로 표시됩니다
