import streamlit as st
import numpy as np, pandas as pd, cv2, plotly.graph_objects as go, time
from PIL import Image
from datetime import datetime

st.set_page_config(page_title="ALLOUSH AI V3",page_icon="📊",layout="wide")
st.markdown("""<style>.block-container{max-width:1200px;padding-top:1rem}.hero{padding:22px;border-radius:18px;background:linear-gradient(110deg,#101a35,#07566a);color:white}div[data-testid=stMetric]{background:#121b2e;border:1px solid #293950;padding:12px;border-radius:14px}</style>""",unsafe_allow_html=True)
if "history" not in st.session_state: st.session_state.history=[]
st.markdown('<div class="hero"><h1>ALLOUSH AI — V3</h1><h3>FAST CHART ANALYTICS</h3><p>تحليل الشموع • رسوم بيانية • مؤشرات وصفية</p></div>',unsafe_allow_html=True)
st.warning("تحليل بصري لصورة ثابتة فقط؛ لا يوجد اتصال حي بـ Olymp Trade. الإحداثيات بالبكسل وليست أسعاراً فعلية، ومؤشر النمط ليس احتمال ربح.")
with st.sidebar:
    st.header("الإعدادات")
    asset=st.text_input("زوج التداول","EUR/USD")
    tf=st.selectbox("الإطار الزمني",["5 ثوانٍ","15 ثانية","30 ثانية","دقيقة","5 دقائق","15 دقيقة","ساعة"],3)
    horizon=st.selectbox("مدة التقييم",[45,60,90,120,180,300],0,format_func=lambda x:f"{x} ثانية")
    depth=st.select_slider("عدد الشموع",options=[10,20,30,50],value=20)

def detect(rgb):
    h,w=rgb.shape[:2]; scale=min(1,1200/max(h,w))
    if scale<1: rgb=cv2.resize(rgb,(int(w*scale),int(h*scale)),interpolation=cv2.INTER_AREA)
    hsv=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)
    green=cv2.inRange(hsv,np.array([32,40,35]),np.array([100,255,255]))
    red=cv2.bitwise_or(cv2.inRange(hsv,np.array([0,45,35]),np.array([13,255,255])),cv2.inRange(hsv,np.array([168,45,35]),np.array([180,255,255])))
    mask=(green>0)|(red>0); xs=np.flatnonzero(mask.sum(0)>=max(2,int(rgb.shape[0]*.006)))
    groups=[]
    if xs.size:
        s=prev=int(xs[0])
        for x in xs[1:]:
            x=int(x)
            if x-prev>3: groups.append((s,prev)); s=x
            prev=x
        groups.append((s,prev))
    out=[]; H,W=mask.shape
    for a,b in groups:
        if b-a+1>max(40,int(W*.055)): continue
        g=green[:,a:b+1]>0; r=red[:,a:b+1]>0
        if g.sum()+r.sum()<max(5,int(H*.012)): continue
        yy=np.flatnonzero((g|r).any(1))
        if len(yy)<3: continue
        out.append({"direction":"صاعدة" if g.sum()>=r.sum() else "هابطة","high":yy.min(),"low":yy.max(),"range":yy.max()-yy.min()+1})
    return out

st.subheader("1 — ارفع صورة الشارت")
f=st.file_uploader("PNG / JPG / WEBP",type=["png","jpg","jpeg","webp"])
if f:
    im=Image.open(f).convert("RGB"); st.image(im,use_container_width=True)
    with st.expander("تعديل منطقة الشموع (اختياري)"):
        a,b,c,d=st.columns(4)
        with a: L=st.slider("يسار %",0,80,8)
        with b: R=st.slider("يمين %",20,100,96)
        with c: T=st.slider("أعلى %",0,80,8)
        with d: B=st.slider("أسفل %",20,100,92)
    crop=im.crop((int(im.width*L/100),int(im.height*T/100),int(im.width*R/100),int(im.height*B/100)))
    st.image(crop,caption="منطقة التحليل",use_container_width=True)
    if st.button("⚡ تحليل سريع وإنشاء الرسوم",type="primary",use_container_width=True):
        t0=time.perf_counter(); candles=detect(np.asarray(crop)); elapsed=time.perf_counter()-t0
        if len(candles)<3: st.error("لم نكتشف شموعاً كافية. استخدم صورة أوضح أو عدّل القص.")
        else:
            df=pd.DataFrame(candles[-depth:]).reset_index(drop=True)
            df["شمعة"]=np.arange(1,len(df)+1); df["mid"]=(df.high+df.low)/2
            df["MA5"]=df.mid.rolling(min(5,len(df))).mean()
            up=int((df.direction=="صاعدة").sum()); down=len(df)-up
            displacement=float(df.mid.iloc[0]-df.mid.iloc[-1])
            score=.55*(up-down)/len(df)+.45*np.tanh(displacement/max(5,float(df.mid.std() or 1)*1.5))
            trend="ميل صاعد ↑" if score>.22 else ("ميل هابط ↓" if score<-.22 else "محايد / غير واضح")
            strength=int(np.clip(50+abs(score)*40,10,90))
            x1,x2,x3,x4=st.columns(4)
            x1.metric("الشموع المكتشفة",len(candles)); x2.metric("العينة",len(df)); x3.metric("صاعدة / هابطة",f"{up}/{down}"); x4.metric("زمن التحليل",f"{elapsed:.3f} ث")
            st.subheader("2 — النتيجة")
            st.success(trend) if score>.22 else st.error(trend) if score<-.22 else st.info(trend)
            st.metric("مؤشر قوة النمط البصري",f"{strength}/100")
            st.caption("هذا مؤشر وصفي غير معاير، وليس احتمال نجاح أو توصية تداول.")
            st.subheader("3 — الرسم البياني")
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=df.شمعة,y=-df.mid,mode="lines+markers",name="المسار البصري"))
            fig.add_trace(go.Scatter(x=df.شمعة,y=-df.MA5,mode="lines",name="متوسط 5 شموع"))
            fig.update_layout(template="plotly_dark",height=360,title="المسار المرئي للشموع (إحداثيات نسبية)",xaxis_title="ترتيب الشمعة",yaxis_title="الموضع الرأسي المعكوس")
            st.plotly_chart(fig,use_container_width=True)
            c1,c2=st.columns(2)
            with c1:
                bars=go.Figure(go.Bar(x=df.شمعة,y=df["range"],marker_color=["#22c55e" if q=="صاعدة" else "#ef4444" for q in df.direction]))
                bars.update_layout(template="plotly_dark",height=280,title="مدى الشموع بالبكسل",xaxis_title="الشمعة",yaxis_title="المدى")
                st.plotly_chart(bars,use_container_width=True)
            with c2:
                pie=go.Figure(go.Pie(labels=["صاعدة","هابطة"],values=[up,down],hole=.6))
                pie.update_layout(template="plotly_dark",height=280,title="توزيع الاتجاهات")
                st.plotly_chart(pie,use_container_width=True)
            st.subheader("4 — تفاصيل العينة")
            st.dataframe(df[["شمعة","direction","range","mid"]].rename(columns={"direction":"الاتجاه","range":"المدى المرئي px","mid":"الموضع النسبي"}),use_container_width=True,hide_index=True)
            st.write(f"الأصل: **{asset}** | الإطار: **{tf}** | أفق التقييم المختار: **{horizon} ثانية**")
            st.session_state.history.append({"الوقت":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"الأصل":asset,"الميل":trend,"قوة النمط":strength,"زمن التحليل":round(elapsed,3)})
else: st.info("ارفع لقطة واضحة للشارت بعد إخفاء أي معلومات حساب شخصية.")
st.divider(); st.subheader("5 — سجل التحليلات")
if st.session_state.history:
    hist=pd.DataFrame(st.session_state.history); st.dataframe(hist,use_container_width=True,hide_index=True)
    st.download_button("تنزيل السجل CSV",hist.to_csv(index=False).encode("utf-8-sig"),"alloush_v3_history.csv","text/csv")
else: st.caption("لا توجد تحليلات في هذه الجلسة.")
st.caption("ALLOUSH AI V3 — تحليل صور تجريبي سريع، لا يتصل بالمنصة ولا يقرأ أسعاراً حية.")
