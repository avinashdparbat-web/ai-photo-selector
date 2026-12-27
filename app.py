import streamlit as st
import cv2
import numpy as np
from PIL import Image
import io
import zipfile

st.set_page_config(page_title="AI Photo Selector", page_icon="📸", layout="wide")

st.title("📸 AI फोटो सिलेक्शन (Auto Culling)")
st.write("तुमचे फोटो अपलोड करा; AI आपोआप शार्पनेस आणि लाइटिंग तपासून सर्वोत्तम फोटो वेगळे करेल.")

# साइडबार सेटिंग्ज
st.sidebar.header("⚙️ सिलेक्शन सेटिंग्ज")
blur_threshold = st.sidebar.slider("शार्पनेस मर्यादा (Sharpness Score)", 20, 300, 100, help="जास्त आकडा म्हणजे अधिक शार्प फोटो")
min_brightness = st.sidebar.slider("किमान ब्राइटनेस (Min Brightness)", 10, 100, 40)
max_brightness = st.sidebar.slider("कमाल ब्राइटनेस (Max Brightness)", 150, 250, 220)

def analyze_image(image_bytes):
    # इमेज OpenCV फॉरमॅटमध्ये वाचणे
    file_bytes = np.asarray(bytearray(image_bytes), dtype=np.uint8)
    img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 1. शार्पनेस (Laplacian Variance) तपासणे
    sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()

    # 2. ब्राइटनेस तपासणे
    brightness = np.mean(gray)

    return round(sharpness, 1), round(brightness, 1)

uploaded_files = st.file_uploader(
    "फोटो निवडा (एकाच वेळी अनेक फोटो अपलोड करू शकता)",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True
)

if uploaded_files:
    selected_photos = []
    rejected_photos = []

    with st.spinner("AI तुमचे फोटो तपासत आहे..."):
        for file in uploaded_files:
            img_bytes = file.read()
            sharpness, brightness = analyze_image(img_bytes)

            reasons = []
            if sharpness < blur_threshold:
                reasons.append("ब्लर / आउट-ऑफ-फोकस")
            if brightness < min_brightness:
                reasons.append("खूप गडद (Dark)")
            elif brightness > max_brightness:
                reasons.append("जास्त उजेड (Overexposed)")

            photo_data = {
                "name": file.name,
                "bytes": img_bytes,
                "sharpness": sharpness,
                "brightness": brightness,
                "reasons": reasons
            }

            if not reasons:
                selected_photos.append(photo_data)
            else:
                rejected_photos.append(photo_data)

    # सारांश (Summary)
    col1, col2, col3 = st.columns(3)
    col1.metric("एकूण फोटो", len(uploaded_files))
    col2.metric("✅ निवडलेले (Best)", len(selected_photos))
    col3.metric("❌ बाजूला काढलेले", len(rejected_photos))

    # निवडलेले फोटो ZIP म्हणून डाऊनलोड करण्याचे बटण
    if selected_photos:
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            for photo in selected_photos:
                zf.writestr(photo["name"], photo["bytes"])
        st.download_button(
            label=f"⬇️ सर्व {len(selected_photos)} निवडलेले फोटो डाऊनलोड करा (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="selected_best_photos.zip",
            mime="application/zip",
            type="primary"
        )

    tab1, tab2 = st.tabs([f"✅ निवडलेले फोटो ({len(selected_photos)})", f"❌ बाजूला काढलेले ({len(rejected_photos)})"])

    with tab1:
        if selected_photos:
            cols = st.columns(3)
            for idx, photo in enumerate(selected_photos):
                with cols[idx % 3]:
                    st.image(photo["bytes"], use_container_width=True)
                    st.caption(f"**{photo['name']}** | शार्पनेस: {photo['sharpness']} | लाइट: {photo['brightness']}")
        else:
            st.info("सध्याच्या सेटिंग्जमध्ये कोणताही फोटो निवडला गेला नाही. साइडबारमधून शार्पनेस मर्यादा कमी करून पहा.")

    with tab2:
        if rejected_photos:
            cols = st.columns(3)
            for idx, photo in enumerate(rejected_photos):
                with cols[idx % 3]:
                    st.image(photo["bytes"], use_container_width=True)
                    st.error(f"**{photo['name']}** — कारण: {', '.join(photo['reasons'])}")
        else:
            st.success("सर्व फोटो उत्तम आहेत!")
          
