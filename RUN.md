# 날씨 검색 웹페이지 실행 방법

이 웹앱은 입력한 지역을 Open-Meteo Geocoding API로 검색하고, 해당 위치의 오늘 시간별 날씨를 불러와 Matplotlib 기온 그래프로 표시합니다. API 키는 필요하지 않습니다.

## 1. 가상환경 만들기 (권장)

PowerShell에서 프로젝트 폴더로 이동한 뒤 실행합니다.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

PowerShell 실행 정책 때문에 활성화가 차단되면 가상환경을 활성화하지 않고 아래처럼 `.venv`의 Python을 직접 사용해도 됩니다.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## 2. 패키지 설치

```powershell
python -m pip install -r requirements.txt
```

## 3. 웹 서버 실행

```powershell
python app.py
```

브라우저에서 다음 주소를 엽니다.

```text
http://127.0.0.1:5000
```

검색창에 `서울`, `부산`, `Tokyo`, `New York` 또는 우편번호를 입력하면 오늘 날씨와 시간별 기온 그래프가 표시됩니다.

서버를 종료하려면 터미널에서 `Ctrl+C`를 누릅니다.

## Vercel 배포

Vercel은 루트의 `app.py`에 선언된 Flask `app`을 자동으로 감지합니다. 별도의 Build Command나 Output Directory는 설정하지 않습니다. Python 버전은 `.python-version`에서 3.12로 고정되어 있습니다.

### Git 저장소로 배포

1. 프로젝트를 GitHub, GitLab 또는 Bitbucket 저장소에 푸시합니다.
2. Vercel 대시보드에서 **Add New → Project**를 선택합니다.
3. 저장소를 가져오고 Framework Preset은 자동 감지 상태로 둡니다.
4. Build Command와 Output Directory를 비워둔 채 **Deploy**를 누릅니다.

### Vercel CLI로 배포

Node.js와 Vercel CLI가 설치되어 있다면 다음 명령을 사용합니다. 공식 Flask 지원에는 Vercel CLI 48.2.10 이상이 필요합니다.

```powershell
npm install -g vercel
vercel login
vercel
```

프로덕션 배포:

```powershell
vercel --prod
```

Vercel 환경을 로컬에서 재현하려면 다음 명령을 사용합니다.

```powershell
vercel dev
```

### 서버리스 환경 대응

Vercel Functions의 배포 파일시스템은 읽기 전용입니다. 따라서 웹 요청으로 만든 Matplotlib 그래프는 디스크에 저장하지 않고 메모리에서 Base64 PNG로 만들어 페이지에 바로 삽입합니다. Matplotlib 캐시가 필요한 경우에는 쓰기 가능한 임시 디렉터리(`/tmp`)가 자동 사용됩니다.

`vercel.json`은 한국 사용자와 가까운 서울 리전(`icn1`)을 지정하며, `.vercelignore`는 로컬 캐시와 생성 이미지가 배포 번들에 포함되지 않도록 합니다.

## 파일 구성

- `app.py`: Flask 서버, 위치 검색, 날씨 조회 처리
- `open_meteo_hourly.py`: Open-Meteo 예보 조회와 Matplotlib 그래프 생성
- `templates/index.html`: 웹페이지 구조
- `static/style.css`: 반응형 화면 스타일
- `.python-version`: Vercel Python 3.12 지정
- `vercel.json`: Vercel 실행 리전 설정
- `.vercelignore`: 배포에서 제외할 로컬 파일 설정

## 참고

- 인터넷 연결이 필요합니다.
- 개발용 서버이므로 외부 공개 서비스에는 Flask 개발 서버를 그대로 사용하지 마세요.
- 날씨 데이터는 [Open-Meteo](https://open-meteo.com/)에서 제공합니다.

## 위치 검색 서비스 참고

위치 검색은 Open-Meteo Geocoding API를 우선 사용합니다. Open-Meteo가 한글 지명을 찾지 못할 때에만 OpenStreetMap의 공개 Nominatim 서비스가 보조로 호출됩니다. 이 앱은 사용자가 검색 버튼을 누른 경우에만 요청하고, 동일 검색어는 메모리에 캐시하며, 서비스 식별용 `User-Agent`를 전송합니다.

공개 Nominatim은 소규모 데모 용도이며 **초당 최대 1회 요청, 유효한 User-Agent, 출처 표시 등의 [Nominatim 이용 정책](https://operations.osmfoundation.org/policies/nominatim/)을 반드시 따라야 합니다.** 트래픽이 있는 운영 서비스에는 공개 서버를 그대로 사용하지 말고 자체 Nominatim 인스턴스나 적절한 상용 지오코딩 서비스를 사용하세요. 자체 인스턴스 주소는 환경 변수로 교체할 수 있습니다.

```powershell
$env:NOMINATIM_URL="https://your-nominatim.example.com/search"
python app.py
```
