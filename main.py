import streamlit as st
from PIL import Image, ImageEnhance, ImageFilter
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from io import BytesIO
import zipfile



def apply_filter(image, filter_type):
    if filter_type == "BLUR":
        return image.filter(ImageFilter.BLUR)
    elif filter_type == "CONTOUR":
        return image.filter(ImageFilter.CONTOUR)
    elif filter_type == "DETAIL":
        return image.filter(ImageFilter.DETAIL)
    elif filter_type == "EDGE_ENHANCE":
        return image.filter(ImageFilter.EDGE_ENHANCE)
    return image

def adjust_brightness(image, factor):
    enhancer = ImageEnhance.Brightness(image)
    return enhancer.enhance(factor)

def adjust_contrast(image, factor):
    enhancer = ImageEnhance.Contrast(image)
    return enhancer.enhance(factor)

def process_image(image, filters=None, brightness=1.0, contrast=1.0):
    time.sleep(2) 
    img = image.convert("RGB")
    if filters:
        for f in filters:
            img = apply_filter(img, f)
    img = adjust_brightness(img, brightness)
    img = adjust_contrast(img, contrast)
    return img



def process_images_serial(images, filters=None, brightness=1.0, contrast=1.0):
    results = []
    for img in images:
        results.append(process_image(img, filters, brightness, contrast))
    return results

def process_images_parallel(images, filters=None, brightness=1.0, contrast=1.0, max_workers=4):
    results = [None] * len(images)
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_image, img, filters, brightness, contrast): idx
                   for idx, img in enumerate(images)}
        for future in as_completed(futures):
            idx = futures[future]
            results[idx] = future.result()
    return results


st.title("🖼️ Serial vs Parallel Image Processing Demo")

uploaded_files = st.file_uploader("Upload Images", type=["jpg", "png"], accept_multiple_files=True)

if uploaded_files:
    images = [Image.open(file) for file in uploaded_files]

    st.sidebar.subheader("Processing Options")
    filters_selected = st.sidebar.multiselect(
        "Select Filters",
        options=["BLUR", "CONTOUR", "DETAIL", "EDGE_ENHANCE"],
        default=["BLUR", "DETAIL"]
    )
    brightness = st.sidebar.slider("Brightness", 0.5, 2.0, 1.0, 0.1)
    contrast = st.sidebar.slider("Contrast", 0.5, 2.0, 1.0, 0.1)
    max_workers = st.sidebar.slider("Parallel Workers", 1, 16, min(8, len(images)))

    if st.button("Run Serial & Parallel Demo"):
       
        st.subheader("Serial Execution")
        serial_status = [st.empty() for _ in images]
        for i, ph in enumerate(serial_status):
            ph.text(f"Image {i+1}: Waiting")

        start_time = time.time()
        serial_results = []
        for i, img in enumerate(images):
            serial_status[i].text(f"Image {i+1}: Started")
            serial_results.append(process_image(img, filters_selected, brightness, contrast))
            serial_status[i].text(f"Image {i+1}: Finished")
        serial_time = time.time() - start_time
        st.success(f"Serial processing finished in {serial_time:.2f} seconds!")

      
        st.subheader("Parallel Execution")
        parallel_status = [st.empty() for _ in images]
        for i, ph in enumerate(parallel_status):
            ph.text(f"Image {i+1}: Waiting")

        start_time = time.time()
        results = [None] * len(images)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(process_image, img, filters_selected, brightness, contrast): idx
                       for idx, img in enumerate(images)}
            for future in as_completed(futures):
                idx = futures[future]
                parallel_status[idx].text(f"Image {idx+1}: Finished")
                results[idx] = future.result()
        parallel_results = results
        parallel_time = time.time() - start_time
        st.success(f"Parallel processing finished in {parallel_time:.2f} seconds!")

        st.subheader("Processed Images (Parallel)")
        for img in parallel_results:
            st.image(img, use_container_width=True)

      
        st.subheader("Execution Time Comparison")
        st.write(f"- Serial: {serial_time:.2f} sec")
        st.write(f"- Parallel: {parallel_time:.2f} sec")
        speedup = serial_time / parallel_time if parallel_time > 0 else float('inf')
        st.write(f"✅ Parallel is ~{speedup:.2f}x faster than Serial!")

        
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zip_file:
            for idx, img in enumerate(parallel_results):
                img_bytes = BytesIO()
                img.save(img_bytes, format="PNG")
                zip_file.writestr(f"processed_{idx+1}.png", img_bytes.getvalue())
        zip_buffer.seek(0)

        st.download_button(
            label="Download All Processed Images (Parallel) as ZIP",
            data=zip_buffer,
            file_name="processed_images_parallel.zip",
            mime="application/zip"
        )
