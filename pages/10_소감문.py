
import streamlit as st
from google import genai
from google.genai import types

# ==========================================
# 1. 페이지 설정
# ==========================================

st.set_page_config(
    page_title="AI 소감문 작성 도우미",
    page_icon="📝",
    layout="centered"
)

# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #F8F5EF;
}

.block-container {
    max-width: 850px;
    padding-top: 2.5rem;
}

.main-title {
    text-align: center;
    color: #6F5945;
    font-size: 34px;
    font-weight: 800;
    margin-bottom: 8px;
}

.sub-title {
    text-align: center;
    color: #968675;
    font-size: 15px;
    margin-bottom: 25px;
}

.section-title {
    color: #725C47;
    font-size: 21px;
    font-weight: 700;
    margin-top: 15px;
}

div.stButton > button {
    background-color: #A88C70;
    color: white;
    border: none;
    border-radius: 12px;
    height: 48px;
    font-weight: 700;
}

div.stButton > button:hover {
    background-color: #80684F;
    color: white;
}

div.stDownloadButton > button {
    background-color: #E8DCCB;
    color: #6F5945;
    border: 1px solid #D6C4AE;
    border-radius: 10px;
    height: 45px;
    font-weight: 600;
}

div[data-testid="stExpander"] {
    background-color: #FFFDF9;
    border: 1px solid #E8DDCF;
    border-radius: 12px;
}

div[data-testid="stTextArea"] textarea,
div[data-testid="stTextInput"] input {
    background-color: #FFFDF9;
    border-radius: 10px;
}

div[data-testid="stAlert"] {
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. 단어 데이터 30개
# ==========================================

word_categories = {

    "성장과 발전": {
        "보람": "어떤 일을 한 뒤에 얻는 좋은 결과나 만족감.",
        "성취감": "목적한 바를 이루었을 때 드는 뿌듯한 마음.",
        "터닝포인트": "전환점. 나의 가치관이나 행동이 바뀐 계기.",
        "성장": "지식, 생각, 마음의 크기가 자라남.",
        "원동력": "어떤 일을 추진해 나가는 힘. 앞으로 나아갈 에너지.",
        "발판": "앞으로 더 크게 발전하기 위한 기초나 계기.",
        "시야": "사물을 보고 이해하는 범위. (예: 시야를 넓히다)",
        "자양분": "성장에 밑거름이 된 경험."
    },

    "깨달음과 배움": {
        "성찰": "자기의 마음과 행동을 깊이 되돌아봄.",
        "체득": "몸소 경험하여 깊이 알게 됨.",
        "직시": "사물의 진상을 있는 그대로 똑바로 봄. (예: 현실을 직시하다)",
        "안목": "사물을 보고 분별하는 견식이나 능력.",
        "괴리": "현실과 이상 등의 사이가 떨어져 어긋남. (예: 이상과의 괴리를 느끼다)",
        "간과": "큰 관심 없이 대수롭지 않게 넘김. (예: 간과했던 부분을 깨닫다)",
        "환기": "주의나 생각을 깨워 일으킴. (예: 초심을 환기하다)",
        "맹점": "미처 생각이 미치지 못한 모순되거나 허술한 점."
    },

    "깊이와 태도": {
        "몰입": "깊이 파고들거나 빠짐.",
        "진정성": "참되고 올바른 특성. 진심이 담긴 태도.",
        "치열함": "기세가 세고 격렬함. (예: 치열하게 고민하다)",
        "포용": "남을 너그럽게 감싸 주거나 받아들임.",
        "유대감": "서로 밀접하게 연결되어 있는 듯한 느낌.",
        "시너지": "함께함으로써 생기는 더 큰 효과.",
        "시행착오": "어떤 목표에 이르는 과정에서 겪는 실패와 오류.",
        "유종의 미": "한번 시작한 일을 끝까지 잘 마무리하여 거두는 좋은 결과."
    },

    "향후 다짐과 기대": {
        "여정": "여행의 과정, 혹은 어떤 목표를 향해 나아가는 과정.",
        "밑거름": "더 좋은 결과를 내기 위한 기초나 희생.",
        "발돋움": "어떤 단계로 발전해 나아감. (예: 한 단계 발돋움하다)",
        "지향": "어떤 목표로 뜻이 쏠리어 향함. (예: 미래를 지향하다)",
        "귀감": "거울로 삼아 본받을 만한 모범.",
        "초석": "어떤 일의 기초가 되는 주춧돌."
    }
}

all_words = [
    word
    for category in word_categories.values()
    for word in category.keys()
]


# ==========================================
# 4. 글자 수 계산
# 공백 포함, 줄바꿈 제외
# ==========================================

def count_characters(text):
    return len(
        text.replace("\n", "").replace("\r", "")
    )


# ==========================================
# 5. AI 소감문 생성 함수
# ==========================================

def generate_review(
    client,
    education,
    target_length,
    selected_words,
    personal_experience
):

    words_text = ", ".join(selected_words)

    if personal_experience.strip():
        experience_text = personal_experience.strip()
    else:
        experience_text = (
            "사용자가 별도의 경험을 입력하지 않았음. "
            "실제로 겪지 않은 구체적인 사건을 만들어내지 말고, "
            "교육 주제에서 자연스럽게 생각할 수 있는 일반적인 "
            "느낀 점과 생각을 중심으로 작성할 것."
        )

    prompt = f"""
너는 고등학생의 학교 교육 소감문 작성을 도와주는 글쓰기 전문가야.

아래 조건을 모두 지켜 소감문을 작성해 줘.

[기본 정보]
- 교육 주제: {education}
- 목표 글자 수: 정확히 {target_length}자
- 글자 수 기준: 공백 포함, 줄바꿈 제외
- 반드시 사용해야 하는 단어: {words_text}

[학생이 직접 작성한 간단한 소감]
{experience_text}

[작성 규칙]

1. 선택한 단어를 빠짐없이 모두 활용할 것.
2. 선택 단어를 억지로 끼워 넣지 말고 문맥에 자연스럽게 사용할 것.
3. 교육의 주제와 관련된 내용을 구체적으로 작성할 것.
4. 교육을 통해 새롭게 알게 된 점과 느낀 점을 포함할 것.
5. 학생이 입력한 경험이 있다면 해당 내용을 중심으로 확장할 것.
6. 입력한 경험의 의미를 왜곡하거나 새로운 경험을 지어내지 말 것.
7. 별도의 경험이 입력되지 않았다면 개인의 구체적인 행동이나 사건을 지어내지 말 것.
8. 마지막에는 앞으로의 다짐이나 실천 의지를 포함할 것.
9. 고등학생이 직접 작성한 것처럼 자연스럽고 진솔하게 작성할 것.
10. 지나치게 어려운 단어나 과장된 표현은 피할 것.
11. 서론, 본론, 결론이 자연스럽게 이어지도록 작성할 것.
12. 제목이나 작성 안내, 글자 수 설명은 출력하지 말 것.
13. 목표 글자 수에 최대한 가깝게 작성하고 최종적으로 정확히 {target_length}자가 되도록 조정할 것.

소감문 본문만 출력해 줘.
"""

    response = client.models.generate_content(
        model="gemini-4-hydrogen",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.5,
            max_output_tokens=4096
        )
    )

    result = (response.text or "").strip()

    if not result:
        raise ValueError("AI가 소감문을 생성하지 못했습니다.")

    # 목표 글자 수와 다르면 한 번 더 수정
    actual_length = count_characters(result)

    if actual_length != target_length:

        revise_prompt = f"""
다음 소감문을 수정해 줘.

[목표 글자 수]
정확히 {target_length}자

[현재 글자 수]
{actual_length}자

[글자 수 계산]
공백 포함, 줄바꿈 제외

[반드시 유지할 조건]
- 기존 교육 주제 유지
- 선택 단어 모두 유지: {words_text}
- 학생이 입력한 경험의 의미 유지
- 고등학생다운 자연스럽고 진솔한 문체 유지
- 교육을 통해 느낀 점과 앞으로의 다짐 유지
- 새로운 경험을 지어내지 말 것

글자 수가 부족하면 내용을 자연스럽게 보충하고,
초과하면 중복되거나 불필요한 표현을 줄여 줘.

정확히 {target_length}자가 되도록 수정해 줘.

[기존 소감문]
{result}

소감문 본문만 출력해 줘.
"""

        revised_response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=revise_prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=4096
            )
        )

        revised_text = (revised_response.text or "").strip()

        if revised_text:
            result = revised_text

    return result


# ==========================================
# 6. 제목
# ==========================================

st.markdown(
    '<div class="main-title">나의 교육 소감문</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">'
    '교육을 통해 느낀 생각과 배움을 나만의 글로 완성해 보세요.'
    '</div>',
    unsafe_allow_html=True
)

st.divider()


# ==========================================
# 7. 교육 정보 입력
# ==========================================

st.markdown(
    '<div class="section-title">01. 교육 정보 입력</div>',
    unsafe_allow_html=True
)

education = st.text_input(
    "어떤 교육을 받았나요?",
    placeholder="예: 다문화 교육, 장애 이해 교육, 노동인권 교육"
)

target_length = st.number_input(
    "원하는 소감문 글자 수",
    min_value=100,
    max_value=2000,
    value=400,
    step=50
)

st.caption("공백을 포함하고 줄바꿈은 제외한 글자 수를 기준으로 합니다.")

st.divider()


# ==========================================
# 8. 간단한 소감 입력 (선택사항)
# ==========================================

st.markdown(
    '<div class="section-title">02. 나의 생각 입력</div>',
    unsafe_allow_html=True
)

st.write(
    "교육을 듣고 기억에 남았던 내용이나 느낀 점을 간단하게 적어 주세요."
)

personal_experience = st.text_area(
    "나의 간단한 소감 (선택사항)",
    placeholder=(
        "예: 이번 교육을 통해 평소 깊이 생각하지 못했던 부분을 "
        "새롭게 알게 되었다. 특히 다른 사람의 입장에서 생각하는 "
        "것이 중요하다고 느꼈다."
    ),
    height=130
)

st.caption(
    "이 입력칸은 선택사항입니다. 비워 두어도 소감문을 작성할 수 있습니다."
)

st.divider()


# ==========================================
# 9. 단어 선택
# ==========================================

st.markdown(
    '<div class="section-title">03. 소감문 핵심 단어 선택</div>',
    unsafe_allow_html=True
)

st.write(
    "아래 30개 단어 중 소감문에 사용하고 싶은 단어를 선택해 주세요."
)

st.info("최소 2개부터 최대 20개까지 선택할 수 있습니다.")

# 체크박스 상태 초기화
for word in all_words:
    st.session_state.setdefault(f"word_{word}", False)

selected_words = []

# 카테고리별 단어 표시
for category, words in word_categories.items():

    with st.expander(category, expanded=True):

        for word, meaning in words.items():

            # 현재 선택 개수 확인
            current_count = sum(
                bool(st.session_state.get(f"word_{w}", False))
                for w in all_words
            )

            # 20개 선택 시 나머지 단어 선택 제한
            is_disabled = (
                current_count >= 20
                and not st.session_state[f"word_{word}"]
            )

            checked = st.checkbox(
                f"**{word}** : {meaning}",
                key=f"word_{word}",
                disabled=is_disabled
            )

            if checked:
                selected_words.append(word)


# ==========================================
# 10. 선택 단어 개수 표시
# ==========================================

st.write("")

selected_count = len(selected_words)

st.markdown(
    f"**선택한 단어: {selected_count} / 20개**"
)

progress_value = min(selected_count / 20, 1.0)

st.progress(progress_value)

if selected_count < 2:
    st.warning("단어를 최소 2개 이상 선택해 주세요.")

elif selected_count <= 20:
    st.success(f"{selected_count}개의 단어를 선택했습니다.")

st.divider()


# ==========================================
# 11. 소감문 생성
# ==========================================

st.markdown(
    '<div class="section-title">04. AI 소감문 생성</div>',
    unsafe_allow_html=True
)

st.write(
    "입력한 교육 정보와 선택한 단어를 바탕으로 소감문을 작성합니다."
)

if st.button(
    "소감문 생성하기",
    use_container_width=True
):

    if not education.strip():
        st.error("교육 종류를 먼저 입력해 주세요.")

    elif selected_count < 2:
        st.error("단어를 최소 2개 이상 선택해 주세요.")

    elif selected_count > 20:
        st.error("단어는 최대 20개까지만 선택할 수 있습니다.")

    else:

        try:

            # Streamlit Secrets에서 API 키 가져오기
            api_key = st.secrets.get("gemini_api", "")

            if not api_key:
                st.error(
                    "Gemini API 키가 없습니다. "
                    "Streamlit Secrets에 gemini_api를 등록해 주세요."
                )

            else:

                client = genai.Client(api_key=api_key)

                with st.spinner(
                    "선택한 단어를 분석하고 소감문을 작성하고 있습니다..."
                ):

                    result = generate_review(
                        client=client,
                        education=education,
                        target_length=int(target_length),
                        selected_words=selected_words,
                        personal_experience=personal_experience
                    )

                # 결과 저장
                st.session_state["edited_result"] = result

                st.success("소감문 작성이 완료되었습니다!")

        except Exception as e:

            st.error(
                "소감문 생성 중 오류가 발생했습니다. "
                "API 키, 모델 이용 가능 여부 및 사용량을 확인해 주세요."
            )

            st.caption(f"오류 내용: {e}")


# ==========================================
# 12. 결과 출력 및 수정
# ==========================================

if "edited_result" in st.session_state:

    st.divider()

    st.markdown(
        '<div class="section-title">05. 완성된 소감문</div>',
        unsafe_allow_html=True
    )

    st.write(
        "AI가 작성한 소감문을 확인하고 원하는 내용으로 수정해 보세요."
    )

    # 직접 수정할 수 있는 입력창
    edited_result = st.text_area(
        "소감문 수정하기",
        key="edited_result",
        height=350
    )

    # 실시간 글자 수 계산
    actual_count = count_characters(edited_result)

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "현재 글자 수",
            f"{actual_count}자"
        )

    with col2:
        st.metric(
            "목표 글자 수",
            f"{int(target_length)}자"
        )

    if actual_count == int(target_length):
        st.success("목표 글자 수와 정확히 일치합니다!")

    else:
        st.caption(
            f"목표 글자 수와 {abs(actual_count - int(target_length))}자 차이가 있습니다. "
            "직접 수정하면 글자 수도 실시간으로 바뀝니다."
        )

    # 복사 기능
    st.markdown("**소감문 복사하기**")

    st.caption(
        "아래 소감문의 오른쪽 위 복사 아이콘을 누르면 복사할 수 있습니다."
    )

    st.code(
        edited_result,
        language=None
    )

    # 다운로드 기능
    st.download_button(
        label="소감문 TXT 파일 다운로드",
        data=edited_result,
        file_name="교육_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.caption(
        "AI가 작성한 소감문을 실제 교육 경험과 생각에 맞게 최종 확인해 주세요."
    )


# ==========================================
# 13. 하단 안내
# ==========================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#A08E7B;
        font-size:13px;
        padding:10px;
    ">
    나의 배움과 생각을 기록하는 작은 습관<br>
    AI 소감문 작성 도우미
    </div>
    """,
    unsafe_allow_html=True
)
