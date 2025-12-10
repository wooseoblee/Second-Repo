import streamlit as st
import google.generativeai as genai

# 1. 화면 설정
st.set_page_config(page_title="Bio-Chem AI Assistant", page_icon="🧬", layout="wide")
st.title("🧬 바이오/화학 물질 AI 분석기 (Auto-Fix Ver.)")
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

# 3. 메인 기능
col1, col2 = st.columns([3, 1])
with col1:
    chemical_name = st.text_input("물질 이름 입력", placeholder="예: Glucose, Aspirin")
with col2:
    st.write("") 
    st.write("") 
    analyze_btn = st.button("🔍 분석 시작", use_container_width=True)

# 4. 분석 로직
if analyze_btn:
    if not api_key:
        st.error("⚠️ 왼쪽 사이드바에 API Key를 넣어주세요.")
    elif not chemical_name:
        st.warning("⚠️ 물질 이름을 입력해주세요.")
    else:
        status_container = st.empty() # 상태 메시지 표시 공간
        try:
            # 1. API 키 설정
            genai.configure(api_key=api_key)
            
            # 2. [핵심] 사용 가능한 모델 자동으로 찾기
            status_container.info("🤖 사용 가능한 AI 모델을 검색 중입니다...")
            available_models = []
            target_model_name = "gemini-1.5-flash" # 1순위 목표

            try:
                # 구글에게 "나 무슨 모델 쓸 수 있어?" 하고 물어봄
                for m in genai.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        available_models.append(m.name)
                
                # 검색된 모델 중 가장 좋은 것 선택
                if "models/gemini-1.5-flash" in available_models:
                    target_model_name = "gemini-1.5-flash"
                elif "models/gemini-pro" in available_models:
                    target_model_name = "gemini-pro"
                elif available_models:
                    # 아무거나 되는 거 첫 번째꺼 선택 (최후의 수단)
                    target_model_name = available_models[0].replace("models/", "")
            except:
                pass # 검색 실패하면 그냥 기본값 시도

            status_container.success(f"🚀 '{target_model_name}' 모델로 연결했습니다!")
            model = genai.GenerativeModel(target_model_name)

            # 3. AI 분석 시작
            with st.spinner(f"✨ AI가 '{chemical_name}'을(를) 분석 중입니다..."):
                
                # 구조 이미지 주소
                img_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{chemical_name}/PNG?record_type=2d&image_size=large"
                
                # 프롬프트
                prompt = f"""
                역할: 생명과학 교수님.
                주제: '{chemical_name}'에 대한 심층 분석.
                
                다음 3가지 항목을 한국어로 자세히 설명해줘:
                1. [기본 정보]: 화학식(LaTeX), 분자량, 물리적 성질
                2. [용도 및 독성]: 주요 용도와 인체 독성/부작용 (기전 포함)
                3. [생명과학 연결점]: 생체 내 대사 경로, 효소 작용, 수용체 상호작용 등 전공 지식
                
                형식: 마크다운.
                """
                
                response = model.generate_content(prompt)
                status_container.empty() # 상태 메시지 삭제
                
            # 4. 결과 출력
            st.success("분석 완료!")
            
            tab1, tab2 = st.tabs(["📝 분석 리포트", "🧩 분자 구조"])
            
            with tab1:
                st.markdown(response.text)
            
            with tab2:
                st.subheader("구조 이미지")
                st.image(img_url, caption=f"Source: PubChem ({chemical_name})", width=400)

        except Exception as e:
            st.error("❌ 오류가 발생했습니다.")
            st.error(f"에러 내용: {e}")
            st.warning("팁: API Key가 올바른지 다시 한번 확인해주세요!")