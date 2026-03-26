# YOLO Labeling Tool (Segmentation + Detection)

**Made by Anti-Gravity** 🚀

PyQt5 기반의 YOLO 라벨링 도구입니다.
**Segmentation (폴리곤)** 모드와 **Detection (바운딩 박스)** 모드를 모두 지원합니다.

---

## 📦 설치

### 필수 요구사항
- Python 3.8+
- Windows / macOS / Linux

### 의존성 설치

```bash
pip install PyQt5
```

### 실행 파일 빌드 (선택사항)

```bash
pip install pyinstaller
pyinstaller YOLOSegLabeler.spec
```
→ `dist/YOLOSegLabeler.exe` 생성

---

## 🚀 실행

```bash
cd d:\segmentationLabeling
python labeler.py
```

---

## 🎮 사용법

### 기본 워크플로우

```mermaid
graph TD
    A["1. 클래스 추가 (+ Add)"] --> B["2. 폴더 열기 (Open Dir)"]
    B --> C["3. 클래스 선택"]
    C --> D{"모드 선택"}
    D -->|Segmentation| E["폴리곤 그리기"]
    D -->|Detection| F["바운딩 박스 그리기"]
    E --> G["자동 저장"]
    F --> G
    G --> H["다음 이미지 (D키)"]
```

### Step-by-Step

1. **클래스 추가**: 오른쪽 패널 `+ Add` → 클래스명 입력 (예: `person`, `helmet`, `head`)
2. **모드 선택**: 왼쪽 패널 Mode 드롭다운에서 `🔷 Segmentation` 또는 `🔶 Detection` 선택
3. **폴더 열기**: `📁 Open Dir` → 이미지 폴더 선택
4. **클래스 선택**: 오른쪽 클래스 목록에서 라벨할 클래스 클릭
5. **어노테이션 생성**:
   - **Segmentation**: `✏️ Create Polygon` (또는 `W`) → 객체 윤곽 따라 점 찍기 → 첫 점 근처 클릭으로 닫기(또는 우클릭)
   - **Detection**: `📦 Create BBox` (또는 `W`) → 드래그하여 바운딩 박스 생성
6. **자동 저장**: 폴리곤/BBox 완성 시 자동 저장됨

---

## ⌨️ 단축키

| 키 | 기능 |
|---|------|
| `Ctrl+O` | 이미지 열기 |
| `Ctrl+S` | 저장 |
| `A` | 이전 이미지 |
| `D` | 다음 이미지 |
| `W` | 그리기 모드 토글 |
| `E` | 편집 모드 토글 |
| `V` | 이전 이미지 라벨 복사 |
| `Delete` | 선택된 어노테이션 삭제 |
| `Ctrl+Z` | 되돌리기 (마지막 점/어노테이션) |
| `Esc` | 그리기 취소 |
| `마우스 휠` | 줌 인/아웃 |

---

## 🔷 Segmentation 모드

### 폴리곤 그리기
1. `W`키 또는 `✏️ Create Polygon` 클릭
2. 객체 윤곽을 따라 **좌클릭**으로 점 찍기 (최소 3점)
3. **첫 번째 점** 근처 클릭 시 자동 닫힘 (빨간 원으로 강조)
4. 또는 **우클릭**으로 폴리곤 완성

### 폴리곤 편집
1. `E`키 또는 `🔧 Edit Polygon` 클릭
2. 꼭짓점 드래그: 위치 수정
3. 폴리곤 클릭: 선택 (흰색 테두리로 강조)
4. `Delete`키: 선택된 폴리곤 삭제

### 출력 형식 (YOLO Segmentation)
```
<class_id> <x1> <y1> <x2> <y2> <x3> <y3> ...
```
- 모든 좌표는 0~1 사이 정규화 값
- 예: `0 0.123 0.456 0.234 0.567 0.345 0.678`

---

## 🔶 Detection 모드

### 바운딩 박스 그리기
1. 모드를 `🔶 Detection`으로 전환
2. `W`키 또는 `📦 Create BBox` 클릭
3. **드래그**하여 바운딩 박스 생성

### 바운딩 박스 편집
1. `E`키 또는 `🔧 Edit BBox` 클릭
2. **박스 내부** 드래그: 이동
3. **코너 핸들** 드래그: 크기 조절
4. `Delete`키: 선택된 BBox 삭제

### 출력 형식 (YOLO Detection)
```
<class_id> <x_center> <y_center> <width> <height>
```
- 모든 좌표는 0~1 사이 정규화 값
- 예: `0 0.500 0.400 0.200 0.350`

---

## 📂 폴더 구조

### 권장 데이터셋 구조

```
dataset/
├── images/
│   ├── train/
│   │   ├── img001.jpg
│   │   └── ...
│   └── val/
│       └── ...
├── labels_seg/        ← Segmentation 라벨 (자동 생성)
│   ├── train/
│   │   ├── img001.txt
│   │   └── ...
│   └── val/
│       └── ...
└── labels_det/        ← Detection 라벨 (자동 생성)
    ├── train/
    │   ├── img001.txt
    │   └── ...
    └── val/
        └── ...
```

### 라벨 저장 규칙
- `images/` 폴더 내 이미지 → 자동으로 `labels_seg/` 또는 `labels_det/`에 저장
- `images/` 폴더가 아닌 곳의 이미지 → 같은 디렉토리에 `.txt` 파일 저장

### 설정 파일
- `labeler_config.json`: 클래스 목록이 자동 저장됨

---

## 🎯 YOLO 학습 연동

### data.yaml 예시

```yaml
names:
  0: my_object
path: D:/segmentationLabeling/dataset
train: images/train
val: images/val
```

### Segmentation 학습

```python
from ultralytics import YOLO

model = YOLO("yolov8n-seg.pt")
model.train(data="data.yaml", epochs=100, imgsz=640)
```

### Detection 학습

```python
from ultralytics import YOLO

model = YOLO("yolov8n.pt")
model.train(data="data.yaml", epochs=100, imgsz=640)
```

---

## 🏗 소스 구조

| 클래스/함수 | 역할 |
|------------|------|
| `ImageCanvas` | 이미지 캔버스 위젯: 폴리곤/BBox 렌더링, 마우스 이벤트 처리, 줌 |
| `YOLOSegLabeler` | 메인 윈도우: UI 구성, 파일 I/O, 클래스 관리, 네비게이션 |
| `main()` | 엔트리 포인트 |

### 주요 기능 요약

| 기능 | 설명 |
|------|------|
| 이중 모드 | Segmentation ↔ Detection 전환 |
| 자동 저장 | 폴리곤/BBox 완성 시 자동 저장 |
| 라벨 복사 (`V`) | 이전 이미지의 라벨을 현재 이미지에 복사 |
| 편집 모드 | 꼭짓점/코너 드래그, 이동, 삭제 |
| 줌 | 마우스 휠 또는 버튼으로 0.1x~5.0x |
| 시각적 피드백 | 닫기 가능 표시(빨간 원), 완성 반짝임, 색상 코딩 |
| 라벨 상태 표시 | 라벨 완료 이미지 = 목록에서 초록색 |

---

## 💡 팁

- 이미지 넘기면 **자동 저장**됩니다
- 클래스 설정은 `labeler_config.json`에 저장됩니다
- 라벨 완료된 이미지는 목록에서 **초록색**으로 표시됩니다
- `V`키로 이전 이미지 라벨을 복사한 후 **편집 모드**로 미세조정하면 효율적입니다
- `Ctrl+Z`는 그리는 중이면 마지막 점, 아니면 마지막 어노테이션을 제거합니다
