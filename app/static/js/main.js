

"use strict";

const ALLOWED_EXTENSIONS = new Set(["png", "jpg", "jpeg", "gif", "bmp", "tiff", "webp"]);
const MAX_FILE_BYTES = 16 * 1024 * 1024; 

document.addEventListener("DOMContentLoaded", () => {
  initClientValidation();
  initImagePreview();
  initLoadingIndicator();
  initCopyButton();
  initDownloadButton();
  initFlashAutoDismiss();
});

function initClientValidation() {
  const form = document.getElementById("upload-form");
  const fileInput = document.getElementById("image-input");

  if (!form || !fileInput) return;

  form.addEventListener("submit", (event) => {
    clearInlineError();

    const file = fileInput.files?.[0];

    if (!file) {
      event.preventDefault();
      showInlineError("Please choose an image file before uploading.");
      return;
    }

    const ext = getExtension(file.name);
    if (!ALLOWED_EXTENSIONS.has(ext)) {
      event.preventDefault();
      showInlineError(
        `File type ".${ext || "unknown"}" is not supported. ` +
        `Allowed types: ${[...ALLOWED_EXTENSIONS].join(", ")}.`
      );
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      event.preventDefault();
      showInlineError(
        `File is too large (${humanFileSize(file.size)}). ` +
        `Maximum allowed size is ${humanFileSize(MAX_FILE_BYTES)}.`
      );
      return;
    }

  });
}

function showInlineError(message) {
  
  let errorEl = document.getElementById("client-validation-error");
  if (!errorEl) {
    errorEl = document.createElement("p");
    errorEl.id = "client-validation-error";
    errorEl.className = "validation-error";
    errorEl.setAttribute("role", "alert");
    errorEl.setAttribute("aria-live", "assertive");

    const hint = document.getElementById("file-hint");
    if (hint) {
      hint.insertAdjacentElement("afterend", errorEl);
    } else {
      document.getElementById("file-drop-zone")?.appendChild(errorEl);
    }
  }
  errorEl.textContent = message;
  errorEl.hidden = false;
}

function clearInlineError() {
  const errorEl = document.getElementById("client-validation-error");
  if (errorEl) errorEl.hidden = true;
}

function initImagePreview() {
  const fileInput = document.getElementById("image-input");
  const previewContainer = document.getElementById("image-preview-container");
  const previewImg = document.getElementById("image-preview");
  const previewName = document.getElementById("image-preview-name");

  if (!fileInput || !previewContainer || !previewImg) return;

  fileInput.addEventListener("change", (event) => {
    clearInlineError();
    const file = event.target.files?.[0];

    if (!file) {
      previewContainer.hidden = true;
      return;
    }

    const ext = getExtension(file.name);
    if (!ALLOWED_EXTENSIONS.has(ext)) {
      showInlineError(`".${ext || "unknown"}" is not a supported image type.`);
      previewContainer.hidden = true;
      return;
    }

    if (file.size > MAX_FILE_BYTES) {
      showInlineError(
        `File too large (${humanFileSize(file.size)}). Max: ${humanFileSize(MAX_FILE_BYTES)}.`
      );
      previewContainer.hidden = true;
      return;
    }

    const objectUrl = URL.createObjectURL(file);
    previewImg.src = objectUrl;
    previewImg.alt = `Preview of ${file.name}`;

    if (previewName) {
      previewName.textContent = `${file.name} — ${humanFileSize(file.size)}`;
    }

    previewContainer.hidden = false;
    previewImg.onload = () => URL.revokeObjectURL(objectUrl);
  });
}

function initLoadingIndicator() {
  const form = document.getElementById("upload-form");
  const submitBtn = document.getElementById("submit-btn");
  const loadingIndicator = document.getElementById("loading-indicator");

  if (!form) return;

  form.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return; 

    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Uploading…";
    }
    if (loadingIndicator) {
      loadingIndicator.hidden = false;
    }
  });
}

function initCopyButton() {
  const copyBtn = document.getElementById("copy-btn");
  if (!copyBtn) return;

  copyBtn.addEventListener("click", async () => {
    const targetId = copyBtn.dataset.target;
    const targetEl = targetId ? document.getElementById(targetId) : null;

    if (!targetEl) {
      console.warn("[OCR] Copy target not found:", targetId);
      return;
    }

    try {
      await navigator.clipboard.writeText(targetEl.textContent ?? "");
      copyBtn.textContent = "✅ Copied!";
      setTimeout(() => { copyBtn.textContent = "📋 Copy"; }, 2000);
    } catch (err) {
      console.error("[OCR] Clipboard write failed:", err);
      
      const range = document.createRange();
      range.selectNodeContents(targetEl);
      window.getSelection()?.removeAllRanges();
      window.getSelection()?.addRange(range);
      document.execCommand("copy");
      copyBtn.textContent = "✅ Copied!";
      setTimeout(() => { copyBtn.textContent = "📋 Copy"; }, 2000);
    }
  });
}

function initDownloadButton() {
  const downloadBtn = document.getElementById("download-btn");
  if (!downloadBtn) return;

  downloadBtn.addEventListener("click", () => {
    const outputEl = document.getElementById("extracted-text-output");
    if (!outputEl) return;

    const text = outputEl.textContent ?? "";
    
    const rawName = (downloadBtn.dataset.filename ?? "extracted_text.txt")
      .replace(/[/\\?%*:|"<>]/g, "_");

    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = rawName;
    anchor.style.display = "none";
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
}

function initFlashAutoDismiss() {
  const AUTO_DISMISS_MS = 6000;

  document.querySelectorAll(".flash").forEach((flash) => {
    
    setTimeout(() => {
      flash.style.transition = "opacity 0.4s ease";
      flash.style.opacity = "0";
      setTimeout(() => flash.remove(), 400);
    }, AUTO_DISMISS_MS);
  });
}

function getExtension(filename) {
  const parts = filename.split(".");
  return parts.length > 1 ? parts[parts.length - 1].toLowerCase() : "";
}

function humanFileSize(bytes) {
  const units = ["B", "KB", "MB", "GB"];
  let i = 0;
  while (bytes >= 1024 && i < units.length - 1) { bytes /= 1024; i++; }
  return `${bytes.toFixed(1)} ${units[i]}`;
}
