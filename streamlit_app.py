
import streamlit as st
import qrcode
import random
import base64
import hashlib

from io import BytesIO
from PIL import Image
from urllib.parse import urlparse
from qrcode.exceptions import DataOverflowError


# ==================================================
# Page Configuration
# ==================================================

st.set_page_config(
    page_title="QR Code Generator",
    page_icon="🔳",
    layout="centered"
)

st.title("🔳 QR Code Generator")

st.caption("Generate QR codes from text or images.")


# ==================================================
# Session State
# ==================================================

defaults = {
    "qr_image": None,
    "original_text": "",
    "encoded_text": "",
    "last_shuffle": "",
    "qr_count": 0,
    "result_type": ""
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# Shuffle User Input
# ==================================================

def shuffle_text(text, previous_text=""):

    # Shuffling is impossible if all characters are same
    if len(set(text)) <= 1:
        return text

    characters = list(text)

    rng = random.SystemRandom()

    # Try generating a different permutation
    for _ in range(100):

        rng.shuffle(characters)

        result = "".join(characters)

        if result != text and result != previous_text:
            return result

    # Fallback for strings with limited permutations
    for i in range(1, len(text)):

        result = text[i:] + text[:i]

        if result != text:
            return result

    return text


# ==================================================
# Generate QR Code
# ==================================================

def generate_qr(data, box_size=10):

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=box_size,
        border=4
    )

    qr.add_data(data)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = BytesIO()

    image.save(buffer, format="PNG")

    return buffer.getvalue()


# ==================================================
# Image to Base64
# ==================================================

def image_to_base64(uploaded_file):

    image_bytes = uploaded_file.getvalue()

    encoded = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    mime_type = uploaded_file.type

    return f"data:{mime_type};base64,{encoded}"


# ==================================================
# Save Generated Result
# ==================================================

def save_result(original, encoded, result_type):

    qr_image = generate_qr(encoded, box_size)

    st.session_state.qr_image = qr_image
    st.session_state.original_text = original
    st.session_state.encoded_text = encoded
    st.session_state.result_type = result_type
    st.session_state.qr_count += 1


# ==================================================
# Sidebar
# ==================================================

st.sidebar.header("QR Settings")

box_size = st.sidebar.slider(
    "QR Resolution",
    min_value=5,
    max_value=20,
    value=10
)

st.sidebar.metric(
    "QR Codes Generated",
    st.session_state.qr_count
)


# ==================================================
# Main Interface
# ==================================================

text_tab, image_tab = st.tabs([
    "Text to QR",
    "Image to QR"
])


# ==================================================
# TEXT TO QR
# ==================================================

with text_tab:

    st.subheader("Text to QR Code")

    user_text = st.text_area(
        "Enter your text",
        placeholder="Example: dinesh",
        max_chars=256,
        height=120
    )

    st.caption(
        f"Characters: {len(user_text)} / 256"
    )

    text_mode = st.radio(
        "Select QR Generation Type",
        [
            "Original Text",
            "Shuffle Text"
        ]
    )

    if text_mode == "Original Text":

        st.info(
            "The QR code will contain your original text."
        )

    else:

        st.info(
            "The QR code will contain the same characters "
            "in a randomly shuffled order."
        )

    if st.button(
        "Generate Text QR",
        type="primary",
        key="generate_text"
    ):

        if not user_text.strip():

            st.warning("Please enter some text.")

        else:

            try:

                if text_mode == "Original Text":

                    encoded_text = user_text

                else:

                    encoded_text = shuffle_text(
                        user_text,
                        st.session_state.last_shuffle
                    )

                    if encoded_text == user_text:
                        st.warning(
                            "This text cannot be rearranged "
                            "into a different string."
                        )

                    elif encoded_text == st.session_state.last_shuffle:
                        st.info(
                            "Available distinct permutations "
                            "are limited for this input."
                        )

                save_result(
                    original=user_text,
                    encoded=encoded_text,
                    result_type="Text"
                )

                if text_mode == "Shuffle Text":
                    st.session_state.last_shuffle = encoded_text

                st.success("QR generated successfully.")

            except DataOverflowError:

                st.error("Text exceeds QR code capacity.")

            except Exception as e:

                st.error(f"Generation failed: {e}")


# ==================================================
# IMAGE TO QR
# ==================================================

with image_tab:

    st.subheader("Image to QR Code")

    image_mode = st.radio(
        "Select Image Source",
        [
            "Upload Image",
            "Image URL"
        ]
    )

    if image_mode == "Upload Image":

        uploaded_file = st.file_uploader(
            "Choose an image",
            type=["png", "jpg", "jpeg", "webp"]
        )

        if uploaded_file is not None:

            st.image(
                uploaded_file,
                caption="Uploaded Image",
                width=250
            )

            st.caption(
                f"Image size: {uploaded_file.size:,} bytes"
            )

            st.warning(
                "Only very small images can be stored "
                "directly inside a standard QR code."
            )

            if st.button(
                "Generate Image QR",
                type="primary",
                key="generate_image"
            ):

                try:

                    encoded_image = image_to_base64(
                        uploaded_file
                    )

                    save_result(
                        original=uploaded_file.name,
                        encoded=encoded_image,
                        result_type="Image Base64"
                    )

                    st.success(
                        "Image QR generated successfully."
                    )

                except DataOverflowError:

                    st.error(
                        "Image is too large for a QR code. "
                        "Please use a smaller image or "
                        "select the Image URL option."
                    )

                except Exception as e:

                    st.error(f"Generation failed: {e}")

    else:

        image_url = st.text_input(
            "Enter public image URL",
            placeholder="https://example.com/image.png"
        )

        if st.button(
            "Generate Image URL QR",
            type="primary",
            key="generate_url"
        ):

            parsed_url = urlparse(image_url.strip())

            if (
                parsed_url.scheme not in ["http", "https"]
                or not parsed_url.netloc
            ):

                st.warning(
                    "Please enter a valid HTTP or HTTPS URL."
                )

            else:

                try:

                    save_result(
                        original=image_url.strip(),
                        encoded=image_url.strip(),
                        result_type="Image URL"
                    )

                    st.success(
                        "Image URL QR generated successfully."
                    )

                except Exception as e:

                    st.error(f"Generation failed: {e}")


# ==================================================
# Display QR Result
# ==================================================

if st.session_state.qr_image is not None:

    st.divider()

    st.subheader("Generated QR Code")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Original Input**")

        st.code(
            st.session_state.original_text,
            language=None
        )

    with col2:

        st.markdown("**Encoded QR Content**")

        if st.session_state.result_type == "Image Base64":

            st.code(
                st.session_state.encoded_text[:80] + "...",
                language=None
            )

        else:

            st.code(
                st.session_state.encoded_text,
                language=None
            )

    col1, col2 = st.columns(2)

    col1.metric(
        "Encoded Characters",
        len(st.session_state.encoded_text)
    )

    col2.metric(
        "QR Number",
        st.session_state.qr_count
    )

    # Display QR in center
    left, center, right = st.columns([1, 3, 1])

    with center:

        st.image(
            st.session_state.qr_image,
            use_container_width=True
        )

    # Generate filename based on encoded data
    qr_id = hashlib.sha256(
        st.session_state.encoded_text.encode("utf-8")
    ).hexdigest()[:12]

    st.download_button(
        label="Download QR Code",
        data=st.session_state.qr_image,
        file_name=f"QR_{qr_id}.png",
        mime="image/png",
        use_container_width=True
    )

    if st.session_state.result_type == "Image Base64":

        st.download_button(
            label="Download Encoded Image Data",
            data=st.session_state.encoded_text,
            file_name="image_base64.txt",
            mime="text/plain",
            use_container_width=True
        )

    if st.button("Clear Result", use_container_width=True):

        st.session_state.qr_image = None
        st.session_state.original_text = ""
        st.session_state.encoded_text = ""
        st.session_state.result_type = ""

        st.rerun()


st.divider()

st.caption("QR Code Generator | Python + Streamlit")
 
