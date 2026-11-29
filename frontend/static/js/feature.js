const $ = (id) => document.getElementById(id);
const form = $("featureForm"), runBtn = $("runBtn"), outBox = $("outBox");
const resultArea = $("resultArea"), outActions = $("outActions");
const fileInput = $("fileInput"), promptEl = $("prompt");
let lastText = "";

/* ---------- helpers ---------- */
function setBox(html, cls = "") { outBox.className = "out-box " + cls; outBox.innerHTML = html; }
function setBoxText(text) { outBox.className = "out-box"; outBox.textContent = text; }
function loading(on) {
  runBtn.disabled = on;
  const slow = $("mode") && $("mode").value === "edit" ? " Edit mode takes 3-5 minutes on CPU; the first run also downloads ~4 GB." : "";
  if (on) { setBox('<span class="spinner"></span> Processing… (first run loads the model and can take a while.' + slow + ')', "busy");
            resultArea.innerHTML = ""; outActions.hidden = true; }
}
async function post(fd) {
  const res = await fetch("/api/" + FEATURE.slug, {method: "POST", body: fd});
  let data = {}; try { data = await res.json(); } catch (_) {}
  if (!res.ok) throw new Error(data.error || "Request failed (" + res.status + ")");
  return data;
}
function fmtSize(b) { return (b / 1024 / 1024).toFixed(2) + " MB"; }

/* ---------- example chips ---------- */
document.querySelectorAll(".chip").forEach(c => c.addEventListener("click", () => {
  if (promptEl) { promptEl.value = c.dataset.text; promptEl.focus(); }
  if (c.dataset.mode && $("mode")) $("mode").value = c.dataset.mode;
  if (c.dataset.strength && $("strength")) { $("strength").value = c.dataset.strength; $("strengthVal").textContent = c.dataset.strength; }
}));

/* ---------- file picking ---------- */
if (fileInput) {
  fileInput.addEventListener("change", () => {
    const f = fileInput.files[0]; if (!f) return;
    const url = URL.createObjectURL(f);
    if (FEATURE.input === "audio") { $("audioPreview").src = url; $("audioPreview").classList.remove("hidden"); }
    else { $("imgPreview").src = url; $("imgPreview").classList.remove("hidden"); }
    $("fileChip").textContent = "📁 " + f.name + " (" + fmtSize(f.size) + ")";
    $("fileChip").classList.remove("hidden");
  });
}

/* ---------- strength slider ---------- */
if ($("strength")) $("strength").addEventListener("input", e => $("strengthVal").textContent = e.target.value);

/* ---------- render ---------- */
function render(data) {
  outActions.hidden = false;
  if (FEATURE.output === "text") {
    lastText = data.result; setBoxText(data.result);
  } else if (FEATURE.output === "image") {
    setBox("✅ Image generated successfully!", "ok");
    resultArea.innerHTML = '<img class="out-img" alt="generated image">';
    resultArea.firstChild.src = data.file_url + "?t=" + Date.now();
    $("downloadBtn").href = data.file_url; $("downloadBtn").textContent = "💾 Download PNG";
  } else if (FEATURE.output === "audio") {
    setBox("✅ Audio generated successfully!" + (data.translated ? "\n\n🌐 Spoken text (via " + data.engine + "):\n" + data.translated : ""), "ok");
    resultArea.innerHTML = '<audio class="player" controls></audio>';
    resultArea.firstChild.src = data.file_url;
    const ext = data.file_url.split(".").pop().toUpperCase();
    $("downloadBtn").href = data.file_url; $("downloadBtn").textContent = "💾 Download " + ext;
  }
}

/* ---------- submit ---------- */
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData();
  if (fileInput) {
    if (!fileInput.files[0]) { setBox("⚠️ Please choose a file first.", "err"); return; }
    fd.append(fileInput.name, fileInput.files[0]);
  }
  if (promptEl) {
    const needPrompt = FEATURE.slug !== "image-to-text";
    if (needPrompt && !promptEl.value.trim()) { setBox("⚠️ Please enter some text first.", "err"); return; }
    fd.append("prompt", promptEl.value);
  }
  if ($("lang")) fd.append("lang", $("lang").value);
  if ($("strength")) fd.append("strength", $("strength").value);
  if ($("mode")) fd.append("mode", $("mode").value);

  loading(true);
  try { render(await post(fd)); }
  catch (err) { setBox("❌ " + err.message.replace(/</g, "&lt;"), "err"); }
  finally { runBtn.disabled = false; }
});

/* ---------- clear ---------- */
$("clearBtn").addEventListener("click", () => {
  form.reset(); if ($("strengthVal")) $("strengthVal").textContent = "0.7";
  ["imgPreview", "audioPreview", "fileChip"].forEach(id => $(id) && $(id).classList.add("hidden"));
  setBox(FEATURE.output === "text" ? '<span class="placeholder">Your result will appear here</span>' : "&nbsp;");
  resultArea.innerHTML = ""; outActions.hidden = true;
});

/* ---------- copy ---------- */
if ($("copyBtn")) $("copyBtn").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(lastText); } catch (_) {}
  const b = $("copyBtn"), t = b.textContent; b.textContent = "✅ Copied"; setTimeout(() => b.textContent = t, 1200);
});

/* ---------- live microphone (Audio → Text) ---------- */
if ($("recStart")) {
  let rec, chunks = [];
  const status = (txt, on) => { $("recText").textContent = txt; $("recStatus").classList.toggle("live", !!on); };
  $("recStart").addEventListener("click", async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({audio: true});
      rec = new MediaRecorder(stream); chunks = [];
      rec.ondataavailable = e => chunks.push(e.data);
      rec.onstop = async () => {
        stream.getTracks().forEach(t => t.stop());
        status("Transcribing…");
        const fd = new FormData();
        fd.append("audio", new Blob(chunks, {type: "audio/webm"}), "recording.webm");
        loading(true);
        try { render(await post(fd)); status("Not recording"); }
        catch (err) { setBox("❌ " + err.message.replace(/</g, "&lt;"), "err"); status("Not recording"); }
        finally { runBtn.disabled = false; }
      };
      rec.start(); status("Recording… speak now", true);
      $("recStart").disabled = true; $("recStop").disabled = false;
    } catch (err) { status("Microphone not available: " + err.message); }
  });
  $("recStop").addEventListener("click", () => {
    if (rec && rec.state !== "inactive") rec.stop();
    $("recStart").disabled = false; $("recStop").disabled = true;
  });
}
