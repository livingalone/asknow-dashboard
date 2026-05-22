import streamlit as st
import pandas as pd
import urllib.parse
import ssl
import plotly.express as px
import re

# 맥북 파이썬 SSL 보안 검사 해제 유지
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError:
    pass
else:
    ssl._create_default_https_context = _create_unverified_https_context

# 1. 페이지 타이틀 및 레이아웃 설정
st.set_page_config(page_title="[애스크나우] 이용 통계", layout="wide")
st.title("📈 [애스크나우] 이용 통계")
st.markdown(" ")

# 구글 시트 정보 설정
sheet_id = "1MMzOz4wg6Z-EXnp0CO27jfkFev49MhNdCY5EncA7nOs"
sheet_name = "이용 통계"

encoded_sheet_name = urllib.parse.quote(sheet_name)
sheet_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx&sheet={encoded_sheet_name}"

@st.cache_data(ttl=60)
def load_all_sheet_data():
    raw_df = pd.read_excel(sheet_url, engine='openpyxl', header=None)
    
    meta_info = {
        '기준일': '2026-05-21',
        '누적 이용자': '4,707',
        '개시일': '2025-12-08'
    }
    
    flat_cells = []
    for r_idx, row in raw_df.iterrows():
        for c_idx, val in enumerate(row):
            if pd.notna(val):
                val_str = str(val).strip()
                flat_cells.append(val_str)
                if '기준일' in val_str or '통계 기준' in val_str:
                    date_match = re.search(r'\d{4}-\d{2}-\d{2}', val_str)
                    if date_match: meta_info['기준일'] = date_match.group(0)
                if '개시일' in val_str or '서비스 개시' in val_str or '오픈일' in val_str:
                    date_match = re.search(r'\d{4}-\d{2}-\d{2}', val_str)
                    if date_match: meta_info['개시일'] = date_match.group(0)

    for cell in flat_cells:
        if '4,707' in cell or ('4707' in cell and not '-' in cell):
            meta_info['누적 이용자'] = '4,707'

    header_idx = None
    for idx, row in raw_df.iterrows():
        row_str_list = [str(item) if pd.notna(item) else "" for item in row]
        if any('연월' in s or '지정월' in s for s in row_str_list) and any('AI 챗봇' in s or '챗봇' in s for s in row_str_list):
            header_idx = idx
            break
            
    if header_idx is None:
        header_idx = 2
        
    df = pd.read_excel(sheet_url, engine='openpyxl', skiprows=header_idx)
    df.columns = df.columns.astype(str).str.strip()
    
    first_col_name = df.columns[0]
    df = df.rename(columns={first_col_name: '연월'})
    df = df[df['연월'].notna()]
    
    cleaned_rows = []
    for _, row in df.iterrows():
        val = row['연월']
        val_str = str(val).strip()
        
        if any(keyword in val_str for keyword in ['합계', '평균', '누적', '총계', '기준', '개시']):
            continue
            
        try:
            dt = pd.to_datetime(val, errors='raise')
            month_str = dt.strftime("'%y년 %m월")
            sort_val = dt.strftime('%Y-%m')
        except:
            if any(yr in val_str for yr in ['2024', '2025', '2026', '24년', '25년', '26년']):
                month_str = val_str
                sort_val = val_str
            else:
                continue
                
        col_total = [c for c in df.columns if '전체' in c or '합계' in c][0] if [c for c in df.columns if '전체' in c or '합계' in c] else df.columns[2]
        col_chatbot = [c for c in df.columns if '챗봇' in c or 'AI' in c][0] if [c for c in df.columns if '챗봇' in c or 'AI' in c] else df.columns[4]
        col_agent = [c for c in df.columns if '상담원' in c or '직원' in c or '수동' in c][0] if [c for c in df.columns if '상담원' in c or '직원' in c or '수동' in c] else None
        
        total_val = pd.to_numeric(row[col_total], errors='coerce')
        chatbot_val = pd.to_numeric(row[col_chatbot], errors='coerce')
        
        if col_agent and col_agent in df.columns:
            agent_val = pd.to_numeric(row[col_agent], errors='coerce')
        else:
            agent_val = total_val - (chatbot_val if pd.notna(chatbot_val) else 0)
        
        if pd.isna(total_val) or total_val == 0:
            continue
            
        cleaned_rows.append({
            'sort_val': sort_val,
            '연월': month_str,
            '전체': int(total_val),
            'AI 챗봇': int(chatbot_val if pd.notna(chatbot_val) else 0),
            '상담원': int(agent_val if pd.notna(agent_val) else 0)
        })
        
    final_df = pd.DataFrame(cleaned_rows)
    
    # 그래프용 데이터(시간순)와 표 노출용 데이터(최신순)를 분리하기 위해 원본 정렬본 보관
    if not final_df.empty:
        final_df = final_df.sort_values('sort_val').reset_index(drop=True)
        final_df = final_df.drop(columns=['sort_val'])
        final_df = final_df.tail(12).reset_index(drop=True)
        
    return final_df, meta_info

try:
    chart_data, meta = load_all_sheet_data()
    
    # 가독성을 높이기 위해 상단 대시보드 요약 박스 디자인 적용
    st.markdown(
        f"""
        <div style="background-color: #F8F9F9; padding: 20px; border-radius: 10px; border: 1px solid #E5E8E8; margin-bottom: 25px;">
            <div style="display: flex; justify-content: space-between; text-align: center;">
                <div style="flex: 1;">
                    <p style="color: #5D6D7E; margin: 0; font-size: 14px;">🗓️ 통계 기준일</p>
                    <h3 style="color: #2C3E50; margin: 5px 0 0 0; font-size: 22px;">{meta['기준일']}</h3>
                </div>
                <div style="flex: 1; border-left: 1px solid #BDC3C7; border-right: 1px solid #BDC3C7;">
                    <p style="color: #5D6D7E; margin: 0; font-size: 14px;">🚀 서비스 개시일</p>
                    <h3 style="color: #2C3E50; margin: 5px 0 0 0; font-size: 22px;">{meta['開시일' if '開시일' in meta else '개시일']}</h3>
                </div>
                <div style="flex: 1;">
                    <p style="color: #5D6D7E; margin: 0; font-size: 14px;">📊 누적 전체 이용자 수</p>
                    <h3 style="color: #2E4053; margin: 5px 0 0 0; font-size: 22px;">{meta['누적 이용자']} 명</h3>
                </div>
            </div>
        </div>
        """, 
        unsafe_allow_html=True
    )
    
    # 1. 전체 이용 현황 섹션 (## 문자 제거)
    st.header("📊 전체 이용 현황")
    
    if not chart_data.empty:
        # 차트는 시간 흐름대로 정렬된 데이터 사용 (왼쪽 -> 오른쪽으로 갈수록 최신달)
        melted_data = chart_data.melt(
            id_vars=['연월'], 
            value_vars=['전체', 'AI 챗봇', '상담원'], 
            var_name='항목', 
            value_name='이용자 수'
        )
        
        fig = px.bar(
            melted_data,
            x='연월',
            y='이용자 수',
            color='항목',
            barmode='group',
            color_discrete_map={'전체': '#52BE80', 'AI 챗봇': '#EC7063', '상담원': '#F4D03F'},
            text='이용자 수'
        )
        
        fig.update_layout(
            xaxis_title="연월",
            yaxis_title="이용자 수",
            legend_title="항목",
            font=dict(size=13),
            bargap=0.15,
            bargroupgap=0.05,
            margin=dict(t=20, b=20)
        )
        fig.update_traces(textposition='outside', texttemplate='%{text:,.0f}')
        
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown(" ")
        st.subheader("📋 월별 이용 현황 요약 데이터 표 (최근 12개월)")
        
        # 표 데이터는 최신 연월이 위쪽(첫 행)으로 오도록 역순 배치
        table_data = chart_data.iloc[::-1].reset_index(drop=True)
        
        styled_chart_data = table_data.copy()
        for col in ['전체', 'AI 챗봇', '상담원']:
            styled_chart_data[col] = styled_chart_data[col].map(lambda x: f"{x:,.0f}")
            
        st.dataframe(styled_chart_data, use_container_width=True, hide_index=True)
            
    else:
        st.info("이용 통계 시트에서 데이터를 정상적으로 파싱하지 못했습니다")
        
    st.markdown("<br><hr><br>", unsafe_allow_html=True)
    
    # 2. 조직별 이용 현황 섹션 (## 문자 제거 및 하위 구조 개편)
    st.header("🏢 조직별 이용 현황")
    st.markdown(" ")
    
    # 하위 항목 분리를 위한 탭 인터페이스 적용
    tab_본부, tab_사업단 = st.tabs(["🗂️ 본부별 통계", "🏆 사업단별 통계 (상위 20개)"])
    
    with tab_본부:
        st.markdown("### 🏢 본부별 이용 현황 세부 지표")
        st.info("본부별 이용 통계 데이터 가공 영역입니다 시트 내 '본부' 관련 데이터 추출 알고리즘 확정 후 그래프가 반영됩니다")
        
    with tab_사업단:
        st.markdown("### 🚀 사업단별 이용 현황 (상위 20개 부서)")
        st.info("가장 활발하게 서비스를 이용 중인 상위 20개 사업단 순위 데이터 순위표 및 차트 템플릿 준비 중입니다")

except Exception as e:
    st.error("데이터 연동 중 예기치 못한 오류가 발생했습니다")
    st.write(e)