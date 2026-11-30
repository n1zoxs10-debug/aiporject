\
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

API_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        180deg, #eaf6ff, #f7fbff, #ffffff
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
    background: linear-gradient(135deg,#ffffff,#e5f4ff);
    border-radius: 25px;
    padding: 30px;
    text-align: center;
    border: 1px solid #d9edfc;
    box-shadow: 0 5px 20px rgba(80,140,180,0.10);
}

.weather-temp {
    font-size: 68px;
    font-weight: 800;
    color: #27658e;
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
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. 지역별 좌표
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


# ==========================================
# 4. API 키
# ==========================================

try:
    API_KEY = unquote(st.secrets["kma_api"])
except Exception:
    st.error(
        "기상청 API 키를 찾을 수 없습니다. "
        "Secrets에 kma_api를 등록해 주세요."
    )
    st.stop()


# ==========================================
# 5. 발표 시각 계산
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

    base = now.replace(
        minute=0,
        second=0,
        microsecond=0
    )

    return base.strftime("%Y%m%d"), base.strftime("%H00")


# ==========================================
# 6. API 공통 요청
# ==========================================

def request_weather(endpoint, nx, ny, base_date, base_time):

    params = {
        "serviceKey": API_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON",
        "base_date": base_date,
        "base_time": base_time,
        "nx": nx,
        "ny": ny
    }

    response = requests.get(
        API_URL + endpoint,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    result = response.json()

    header = result.get("response", {}).get("header", {})

    if header.get("resultCode") != "00":
        raise ValueError(
            header.get("resultMsg", "기상청 API 오류")
        )

    items = result["response"]["body"]["items"]["item"]

    return pd.DataFrame(items)


# ==========================================
# 7. 단기예보
# ==========================================

@st.cache_data(ttl=1800)
def get_forecast(nx, ny):

    base_date, base_time = get_base_time()

    return request_weather(
        "/getVilageFcst",
        nx, ny,
        base_date,
        base_time
    )


# ==========================================
# 8. 현재 기온
# ==========================================

@st.cache_data(ttl=600)
def get_current_weather(nx, ny):

    base_date, base_time = get_nowcast_time()

    df = request_weather(
        "/getUltraSrtNcst",
        nx, ny,
        base_date,
        base_time
    )

    return {
        row["category"]: row["obsrValue"]
        for _, row in df.iterrows()
    }


# ==========================================
# 9. 예보값 찾기
# ==========================================

def find_nearest_value(df, date, hour, category):

    rows = df[
        (df["fcstDate"] == date) &
        (df["category"] == category)
    ].copy()

    if rows.empty:
        return None

    rows["hour"] = (
        rows["fcstTime"].astype(int) // 100
    )

    rows["distance"] = abs(rows["hour"] - hour)

    row = rows.sort_values(
        ["distance", "hour"]
    ).iloc[0]

    return row["fcstValue"]


# ==========================================
# 10. 날짜별 최고·최저 기온
# ==========================================

def get_temperature_range(df, date):

    rows = df[
        (df["fcstDate"] == date) &
        (df["category"] == "TMP")
    ].copy()

    if rows.empty:
        return None, None

    temperatures = pd.to_numeric(
        rows["fcstValue"],
        errors="coerce"
    ).dropna()

    if temperatures.empty:
        return None, None

    return (
        temperatures.max(),
        temperatures.min()
    )


# ==========================================
# 11. 날씨 아이콘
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

    return "🌤️", "정보 없음"


# ==========================================
# 12. 제목 및 지역 선택
# ==========================================

now = datetime.now(KST)

st.title("☁️ 오늘의 날씨")

st.caption(
    "오늘의 하늘을 확인해 보세요. "
    "지역별 기상청 날씨 정보를 제공합니다."
)

st.write(
    f"📅 {now.strftime('%Y년 %m월 %d일')} "
    f"({['월','화','수','목','금','토','일'][now.weekday()]})"
)

col1, col2 = st.columns([3, 1])

with col1:

    selected_region = st.selectbox(
        "📍 지역을 선택해 주세요",
        list(REGIONS.keys())
    )

with col2:

    st.write("")
    st.write("")

    if st.button("🔄 새로고침", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ==========================================
# 13. 데이터 가져오기
# ==========================================

nx, ny = REGIONS[selected_region]

try:

    with st.spinner("날씨 정보를 불러오고 있어요..."):

        forecast_df = get_forecast(nx, ny)

        current_data = get_current_weather(nx, ny)

except Exception as e:

    st.error("날씨 정보를 불러오지 못했습니다.")

    st.caption(f"오류 내용: {e}")

    st.stop()


# ==========================================
# 14. 오늘 날씨 계산
# ==========================================

today = now.strftime("%Y%m%d")

current_temp = current_data.get("T1H", "--")

sky = find_nearest_value(
    forecast_df, today, now.hour, "SKY"
)

pty = find_nearest_value(
    forecast_df, today, now.hour, "PTY"
)

if sky is None:
    sky = "1"

if pty is None:
    pty = "0"

icon, status = weather_info(sky, pty)

max_temp, min_temp = get_temperature_range(
    forecast_df, today
)

pop = find_nearest_value(
    forecast_df, today, now.hour, "POP"
)


# ==========================================
# 15. 메인 날씨 카드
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
# 16. 오늘의 상세 정보
# ==========================================

st.subheader("🌤️ 오늘의 날씨 정보")

c1, c2, c3 = st.columns(3)

def display_card(col, label, value):

    with col:

        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-label">{label}</div>
                <div class="info-value">{value}</div>
            </div>
            """,
            unsafe_allow_html=True
        )


display_card(
    c1,
    "최고 기온",
    f"{max_temp}°" if max_temp is not None else "정보 없음"
)

display_card(
    c2,
    "최저 기온",
    f"{min_temp}°" if min_temp is not None else "정보 없음"
)

display_card(
    c3,
    "강수 확률",
    f"{pop}%" if pop is not None else "정보 없음"
)


# ==========================================
# 17. 3일간 예보
# ==========================================

st.subheader("🗓️ 3일간 날씨 예보")

st.caption(
    "아침 09시 · 정오 12시 · 저녁 18시 기준"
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

    date_label = [
        "오늘", "내일", "모레"
    ][day_offset]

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

        icon_value, status_value = weather_info(
            sky_value if sky_value is not None else "1",
            pty_value if pty_value is not None else "0"
        )

        forecast_rows.append({
            "날짜": date_label,
            "시간대": period,
            "날씨": f"{icon_value} {status_value}",
            "기온": f"{temp}°" if temp is not None else "--",
            "강수확률": (
                f"{pop_value}%"
                if pop_value is not None else "--"
            )
        })


forecast_table = pd.DataFrame(forecast_rows)

st.dataframe(
    forecast_table,
    use_container_width=True,
    hide_index=True,
    height=280
)


# ==========================================
# 18. 하단 안내
# ==========================================

st.divider()

st.markdown(
    "☁️ **오늘의 날씨**"
)

st.caption(
    "데이터 출처: 기상청 단기예보 및 초단기실황 API"
)

st.caption(
    "기온은 제공된 예보 자료를 기준으로 계산하며 "
    "지역 대표 좌표에 따라 실제 날씨와 차이가 있을 수 있습니다."
)
