import streamlit as st
import google.generativeai as genai

# 1. 화면 설정
st.set_page_config(page_title="Bio-Chem AI Assistant", page_icon="🧬", layout="wide")
st.title("🧬 바이오/화학 물질 AI 분석기 (Universal Ver.)")
st.markdown("---")

# 2. 사이드바: 설정
with st.sidebar:
    st.header("⚙️ 설정 (Settings)")
    raw_api_key = st.text_input("Google API Key 입력", type="password")
    api_key = raw_api_key.strip() # 공백 제거
    
    st.markdown("[🔑 키 발급받으러 가기](https://aistudio.google.com/app/apikey)")
    
    if api_key:
        st.success(f"키 인식됨: {api_key[:4]}..." + "✅")
    else:
        st.info("키를 입력해주세요.")

    # 대화 기록 초기화 버튼
    if st.button("🗑️ 대화 내용 지우기"):
        st.session_state.messages = []
        st.rerun()

# 3. 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_chemical" not in st.session_state:
    st.session_state.current_chemical = ""

# 4. 메인 기능
col1, col2 = st.columns([3, 1])
with col1:
    chemical_name = st.text_input("물질 이름 입력", placeholder="예: Glucose, Aspirin")
with col2:
    st.write("") 
    st.write("") 
    analyze_btn = st.button("🔍 분석 시작", use_container_width=True)

# -----------------------------------------------------------
# [핵심] 사용 가능한 모델 자동 찾기 함수
# -----------------------------------------------------------
def get_available_model(api_key):
    genai.configure(api_key=api_key)
    try:
        # 사용 가능한 모델 리스트를 다 가져옴
        all_models = [m.name for m in genai.list_models()]
        # 그 중에서 '대화(generateContent)'가 가능한 모델만 필터링
        generative_models = [m for m in all_models if 'generateContent' in genai.get_model(m).supported_generation_methods]
        
        # 우선순위: Flash -> Pro -> 아무거나
        if "models/gemini-1.5-flash" in generative_models:
            return "gemini-1.5-flash"
        elif "models/gemini-pro" in generative_models:
            return "gemini-pro"
        elif generative_models:
            # 리스트에 있는 것 중 아무거나(첫 번째) 이름만 잘라서 반환
            return generative_models[0].split("/")[-1]
        else:
            return None
    except Exception as e:
        return None

# 5. 분석 로직
if analyze_btn:
    if not api_key:
        st.error("⚠️ 왼쪽 사이드바에 API Key를 넣어주세요.")
    elif not chemical_name:
        st.warning("⚠️ 물질 이름을 입력해주세요.")
    else:
        st.session_state.messages = []
        st.session_state.current_chemical = chemical_name
        
        try:
            # [수정됨] 자동으로 모델 찾아서 연결하기
            target_model_name = get_available_model(api_key)
            
            if not target_model_name:
                st.error("❌ 사용 가능한 AI 모델을 찾을 수 없습니다. API Key를 확인해주세요.")
            else:
                # 연결 성공 메시지 (잠깐 보여줌)
                st.toast(f"🤖 '{target_model_name}' 모델로 연결되었습니다!", icon="✅")
                model = genai.GenerativeModel(target_model_name)

                with st.spinner(f"✨ AI가 '{chemical_name}'을(를) 분석 중입니다..."):
                    img_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{chemical_name}/PNG?record_type=2d&image_size=large"
                    
                    prompt = f"""
                    역할: 생명과학 교수님.
                    주제: '{chemical_name}'에 대한 심층 분석.
                    항목: 1.[기본 정보](화학식, 분자량), 2.[용도 및 독성], 3.[생명과학 연결점]
                    형식: 마크다운. 한국어로 설명.
                    """
                    response = model.generate_content(prompt)
                    
                    st.session_state.messages.append({"role": "assistant", "content": response.text})

                # 결과 출력
                st.success("분석 완료!")
                tab1, tab2 = st.tabs(["📝 분석 리포트", "🧩 분자 구조"])
                with tab1: st.markdown(response.text)
                with tab2: 
                    st.subheader("구조 이미지")
                    st.image(img_url, caption=f"Source: PubChem ({chemical_name})", width=400)

        except Exception as e:
            st.error(f"오류 발생: {e}")

# 6. 오토봇 (추가 질문 챗봇)
st.markdown("---")
st.subheader("💬 오토봇: 추가 질문하기")
st.caption(f"현재 분석 중인 물질: {st.session_state.current_chemical if st.session_state.current_chemical else '없음 (먼저 검색해주세요)'}")

for message in st.session_state.messages:
    if message["role"] != "system":
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

if prompt := st.chat_input("이 물질에 대해 더 궁금한 점이 있나요?"):
    if not api_key:
        st.error("API Key가 필요합니다.")
    else:
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        try:
            # [수정됨] 여기도 자동 감지 모델 사용
            target_model_name = get_available_model(api_key)
            model = genai.GenerativeModel(target_model_name)
            
            context_prompt = f"현재 주제는 '{st.session_state.current_chemical}'입니다. 사용자의 질문: {prompt}"
            
            with st.chat_message("assistant"):
                response_stream = model.generate_content(context_prompt, stream=True)
                response_text = ""
                placeholder = st.empty()
                
                for chunk in response_stream:
                    response_text += chunk.text
                    placeholder.markdown(response_text + "▌")
                placeholder.markdown(response_text)
            
            st.session_state.messages.append({"role": "assistant", "content": response_text})

        except Exception as e:
            st.error(f"오류: {e}")
