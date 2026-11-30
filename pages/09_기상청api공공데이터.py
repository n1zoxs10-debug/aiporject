
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="오늘의 날씨",
    page_icon="☁️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")

KMA_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

AIR_URL = (
    "https://apis.data.go.kr/B552584/"
    "ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty"
)

# ==========================================
# 2. 디자인 CSS
# ==========================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        180deg, #eaf6ff 0%, #f7fbff 55%, #ffffff 100%
    );
}

.block-container {
    max-width: 1200px;
    padding-top: 2rem;
}

h1, h2, h3 {
    color: #245477;
}

.weather-card {
    background: linear-gradient(
        135deg, #ffffff, #e5f4ff
    );
    border-radius: 25px;
    padding: 28px;
    text-align: center;
    box-shadow: 0 5px 20px rgba(80,140,180,0.10);
    border: 1px solid #d9edfc;
    margin-bottom: 15px;
}

.weather-temp {
    font-size: 68px;
    font-weight: 800;
    color: #27658e;
    margin: 5px;
}

.weather-icon {
    font-size: 75px;
}

.weather-status {
    font-size: 23px;
    color: #477b9e;
    font-weight: 600;
}

.info-card {
    background: white;
    border-radius: 20px;
    padding: 20px 10px;
    text-align: center;
    border: 1px solid #e0eff9;
    box-shadow: 0 3px 12px rgba(80,140,180,0.07);
}

.info-value {
    font-size: 25px;
    font-weight: 800;
    color: #27658e;
}

.info-label {
    font-size: 14px;
    color: #7292a9;
}

.section-title {
    font-size: 24px;
    font-weight: 800;
    color: #245477;
    margin-top: 30px;
    margin-bottom: 15px;
}

div[data-testid="stSelectbox"] label {
    color: #245477;
    font-weight: bold;
}

.stButton button {
    border-radius: 15px;
    background-color: #65b6e8;
    color: white;
    border: none;
    font-weight: bold;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. 지역별 기상청 격자 좌표
# ==========================================

REGIONS = {
    "서울특별시": (60, 127),
    "부산광역시": (98, 76),
    "대구광역시": (89, 90),
    "인천광역시": (55, 124),
    "광주광역시": (58, 74),
    "대전광역시": (67, 100),
    "울산광역시": (102, 84),
    "세종특별자치시": (66, 103),
    "경기도": (60, 120),
    "강원특별자치도": (73, 134),
    "충청북도": (69, 107),
    "충청남도": (55, 100),
    "전북특별자치도": (63, 89),
    "전라남도": (51, 67),
    "경상북도": (89, 91),
    "경상남도": (91, 77),
    "제주특별자치도": (52, 38)
}

AIR_REGION = {
    "서울특별시": "서울",
    "부산광역시": "부산",
    "대구광역시": "대구",
    "인천광역시": "인천",
    "광주광역시": "광주",
    "대전광역시": "대전",
    "울산광역시": "울산",
    "세종특별자치시": "세종",
    "경기도": "경기",
    "강원특별자치도": "강원",
    "충청북도": "충북",
    "충청남도": "충남",
    "전북특별자치도": "전북",
    "전라남도": "전남",
    "경상북도": "경북",
    "경상남도": "경남",
    "제주특별자치도": "제주"
}


# ==========================================
# 4. API 인증키
# ==========================================

try:
    KMA_KEY = unquote(st.secrets["kma_api"])
except Exception:
    st.error(
        "기상청 API 키를 찾을 수 없습니다. "
        "Streamlit Secrets에 kma_api를 등록해 주세요."
    )
    st.stop()

try:
    AIR_KEY = unquote(st.secrets["airkorea_api"])
except Exception:
    AIR_KEY = None


# ==========================================
# 5. 기상청 발표 시각 계산
# ==========================================

def get_base_time():
    now = datetime.now(KST) - timedelta(minutes=10)

    times = [
        "0200", "0500", "0800", "1100",
        "1400", "1700", "2000", "2300"
    ]

    for t in reversed(times):
        candidate = now.replace(
            hour=int(t[:2]),
            minute=0,
            second=0,
            microsecond=0
        )

        if candidate <= now:
            return candidate.strftime("%Y%m%d"), t

    previous = now - timedelta(days=1)
    return previous.strftime("%Y%m%d"), "2300"


def get_nowcast_time():
    now = datetime.now(KST) - timedelta(minutes=10)
    base = now.replace(minute=0, second=0, microsecond=0)
    return base.strftime("%Y%m%d"), base.strftime("%H00")


# ==========================================
# 6. 기상청 단기예보 API
# ==========================================

@st.cache_data(ttl=1800)
def get_forecast(nx, ny):

    base_date, base_time = get_base_time()

    params = {
        "serviceKey": KMA_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    response = requests.get(
        KMA_URL + "/getVilageFcst",
        params=params,
        timeout=20
    )

    response.raise_for_status()
    result = response.json()

    header = result["response"]["header"]

    if header["resultCode"] != "00":
        raise ValueError(header.get("resultMsg", "예보 조회 실패"))

    items = result["response"]["body"]["items"]["item"]

    df = pd.DataFrame(items)

    return df


# ==========================================
# 7. 현재 기온 조회 API
# ==========================================

@st.cache_data(ttl=600)
def get_current_weather(nx, ny):

    base_date, base_time = get_nowcast_time()

    params = {
        "serviceKey": KMA_KEY,
        "pageNo": 1,
        "numOfRows": 100,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    response = requests.get(
        KMA_URL + "/getUltraSrtNcst",
        params=params,
        timeout=20
    )

    response.raise_for_status()
    result = response.json()

    header = result["response"]["header"]

    if header["resultCode"] != "00":
        raise ValueError(header.get("resultMsg", "실황 조회 실패"))

    items = result["response"]["body"]["items"]["item"]

    return {
        item["category"]: item["obsrValue"]
        for item in items
    }


# ==========================================
# 8. 미세먼지 API
# ==========================================

@st.cache_data(ttl=1800)
def get_air_quality(region):

    if not AIR_KEY:
        return None

    params = {
        "serviceKey": AIR_KEY,
        "returnType": "json",
        "numOfRows": 100,
        "pageNo": 1,
        "sidoName": AIR_REGION[region],
        "ver": "1.0"
    }

    response = requests.get(
        AIR_URL,
        params=params,
        timeout=20
    )

    response.raise_for_status()
    result = response.json()

    items = result.get("response", {}).get(
        "body", {}
    ).get("items", [])

    values = []

    for item in items:
        value = item.get("pm10Value")

        if value is not None and value != "-":
            try:
                values.append(int(value))
            except (ValueError, TypeError):
                pass

    if not values:
        return None

    # 선택한 시도의 측정소 평균
    average = round(sum(values) / len(values))

    return average


def air_status(value):

    if value is None:
        return "정보 없음"

    if value <= 30:
        return "좋음"
    elif value <= 80:
        return "보통"
    elif value <= 150:
        return "나쁨"
    else:
        return "매우 나쁨"


# ==========================================
# 9. 날씨 아이콘 및 상태
# ==========================================

def weather_info(sky, pty):

    sky = str(sky)
    pty = str(pty)

    if pty == "1":
        return "🌧️", "비"
    elif pty == "2":
        return "🌨️", "비/눈"
    elif pty == "3":
        return "❄️", "눈"
    elif pty == "4":
        return "🌦️", "소나기"
    elif pty == "5":
        return "🌧️", "빗방울"
    elif pty == "6":
        return "🌨️", "빗방울/눈날림"
    elif pty == "7":
        return "🌨️", "눈날림"

    if sky == "1":
        return "☀️", "맑음"
    elif sky == "3":
        return "⛅", "구름 많음"
    elif sky == "4":
        return "☁️", "흐림"

    return "🌤️", "날씨 정보 확인 중"


# ==========================================
# 10. 예보 데이터 정리
# ==========================================

def get_value(df, date, time, category):

    rows = df[
        (df["fcstDate"] == date) &
        (df["fcstTime"] == time) &
        (df["category"] == category)
    ]

    if rows.empty:
        return None

    return rows.iloc[0]["fcstValue"]


def get_daily_value(df, date, category):

    rows = df[
        (df["fcstDate"] == date) &
        (df["category"] == category)
    ]

    if rows.empty:
        return None

    values = pd.to_numeric(
        rows["fcstValue"], errors="coerce"
    ).dropna()

    if values.empty:
        return None

    if category == "TMX":
        return values.max()

    if category == "TMN":
        return values.min()

    return values.iloc[0]


def find_nearest_value(df, date, hour, category):

    rows = df[
        (df["fcstDate"] == date) &
        (df["category"] == category)
    ].copy()

    if rows.empty:
        return None

    rows["hour"] = rows["fcstTime"].astype(int) // 100

    rows["distance"] = abs(rows["hour"] - hour)

    # 요청 시간과 가장 가까운 예보
    row = rows.sort_values("distance").iloc[0]

    return row["fcstValue"]


# ==========================================
# 11. 웹사이트 상단
# ==========================================

now = datetime.now(KST)

st.markdown(
    "<h1 style='text-align:center;'>☁️ 오늘의 날씨</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center; color:#7292a9;'>"
    "오늘의 하늘을 확인해 보세요 ✨"
    "</p>",
    unsafe_allow_html=True
)

st.write("")

col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    st.markdown(
        f"<p style='text-align:center;color:#7292a9;'>"
        f"{now.strftime('%Y년 %m월 %d일')} "
        f"· {['월','화','수','목','금','토','일'][now.weekday()]}요일"
        f"</p>",
        unsafe_allow_html=True
    )

    selected_region = st.selectbox(
        "📍 지역을 선택해 주세요",
        list(REGIONS.keys())
    )

    refresh = st.button(
        "🔄 날씨 새로고침",
        use_container_width=True
    )

if refresh:
    st.cache_data.clear()
    st.rerun()


# ==========================================
# 12. 날씨 데이터 가져오기
# ==========================================

nx, ny = REGIONS[selected_region]

try:

    with st.spinner("하늘의 날씨를 불러오는 중이에요..."):

        forecast_df = get_forecast(nx, ny)

        current_data = get_current_weather(nx, ny)

        air_value = get_air_quality(selected_region)

except Exception as e:

    st.error(
        "날씨 정보를 가져오지 못했어요. "
        "API 키와 이용 신청 상태를 확인해 주세요."
    )

    st.caption(f"오류 내용: {e}")
    st.stop()


# ==========================================
# 13. 오늘 날씨 정보
# ==========================================

today = now.strftime("%Y%m%d")

current_temp = current_data.get("T1H", "--")

sky = find_nearest_value(
    forecast_df, today, now.hour, "SKY"
)

pty = find_nearest_value(
    forecast_df, today, now.hour, "PTY"
)

icon, status = weather_info(
    sky if sky is not None else "1",
    pty if pty is not None else "0"
)

max_temp = get_daily_value(
    forecast_df, today, "TMX"
)

min_temp = get_daily_value(
    forecast_df, today, "TMN"
)

pop = find_nearest_value(
    forecast_df, today, now.hour, "POP"
)

if pop is None:
    pop = "--"

# ==========================================
# 14. 메인 날씨 카드
# ==========================================

st.markdown(
    f"""
    <div class="weather-card">
        <div style="color:#7292a9;font-size:18px;">
            📍 {selected_region}의 현재 날씨
        </div>
        <div class="weather-icon">{icon}</div>
        <div class="weather-temp">{current_temp}°</div>
        <div class="weather-status">{status}</div>
        <div style="color:#7292a9;margin-top:15px;">
            오늘도 기분 좋은 하루 보내세요!
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# ==========================================
# 15. 오늘 날씨 상세 정보
# ==========================================

st.markdown(
    '<div class="section-title">🌤️ 오늘의 날씨 정보</div>',
    unsafe_allow_html=True
)

c1, c2, c3, c4 = st.columns(4)

air_text = (
    f"{air_value} ㎍/㎥"
    if air_value is not None
    else "정보 없음"
)

air_grade = air_status(air_value)

info = [
    ("최고 기온", f"{max_temp}°" if max_temp is not None else "--"),
    ("최저 기온", f"{min_temp}°" if min_temp is not None else "--"),
    ("강수 확률", f"{pop}%" if pop != "--" else "--"),
    ("미세먼지", air_text)
]

for col, (label, value) in zip(
    [c1, c2, c3, c4], info
):
    with col:
        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-label">{label}</div>
                <div class="info-value">{value}</div>
                <div class="info-label">
                    {air_grade if label == "미세먼지" else ""}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

if not AIR_KEY:
    st.info(
        "미세먼지 정보를 보려면 Streamlit Secrets에 "
        "airkorea_api 키를 추가해 주세요."
    )


# ==========================================
# 16. 3일간 시간대별 예보
# ==========================================

st.markdown(
    '<div class="section-title">🗓️ 3일간 날씨 예보</div>',
    unsafe_allow_html=True
)

st.caption(
    "아침 09시 · 정오 12시 · 저녁 18시 기준의 예보입니다. "
    "기상청에서 가장 가까운 발표 시간의 자료를 사용합니다."
)

time_periods = [
    ("아침", 9),
    ("정오", 12),
    ("저녁", 18)
]

forecast_rows = []

for day_offset in range(3):

    date_obj = now.date() + timedelta(days=day_offset)
    date_str = date_obj.strftime("%Y%m%d")

    date_label = (
        "오늘" if day_offset == 0
        else "내일" if day_offset == 1
        else "모레"
    )

    for period, hour in time_periods:

        temp = find_nearest_value(
            forecast_df, date_str, hour, "TMP"
        )

        sky_value = find_nearest_value(
            forecast_df, date_str, hour, "SKY"
        )

        pty_value = find_nearest_value(
            forecast_df, date_str, hour, "PTY"
        )

        pop_value = find_nearest_value(
            forecast_df, date_str, hour, "POP"
        )

        if temp is None:
            temp_text = "--"
        else:
            temp_text = f"{float(temp):.1f}°"

        if sky_value is None:
            sky_value = "1"

        if pty_value is None:
            pty_value = "0"

        icon_value, status_value = weather_info(
            sky_value, pty_value
        )

        forecast_rows.append({
            "날짜": date_label,
            "시간대": period,
            "날씨": f"{icon_value} {status_value}",
            "기온": temp_text,
            "강수확률": (
                f"{pop_value}%"
                if pop_value is not None else "--"
            )
        })


# ==========================================
# 17. 예보 표 출력
# ==========================================

forecast_table = pd.DataFrame(forecast_rows)

st.dataframe(
    forecast_table,
    use_container_width=True,
    hide_index=True,
    height=270
)


# ==========================================
# 18. 하단 안내
# ==========================================

st.write("")

st.markdown("""
<div style="
    background:#eaf6ff;
    border-radius:20px;
    padding:22px;
    text-align:center;
    color:#7292a9;
    line-height:1.8;
">
    <b style="color:#477b9e;">☁️ 오늘의 날씨</b><br>
    기상청 단기예보 조회서비스를 활용한 날씨 정보입니다.<br>
    예보는 발표 시각과 지역에 따라 달라질 수 있습니다.<br>
    <span style="font-size:12px;">
    데이터 출처: 기상청 · 한국환경공단 에어코리아
    </span>
</div>
""", unsafe_allow_html=True)
