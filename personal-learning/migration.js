(() => {
  const link = document.getElementById("open");
  link.hash = location.hash;
  const keys = [
    "techlex_v1", "speech_pref_v1", "personal_ai_v1", "personal_ai_practice_v1",
    "personal_ai_prompts_v1", "personal_dev_v1", "personal_coding_v1",
  ];
  const status = document.getElementById("status");
  try {
    document.getElementById("records").hidden = !keys.some(key => localStorage.getItem(key) !== null);
  } catch {
    status.textContent = "浏览器限制了此页读取学习记录。请使用原来学习时的浏览器和地址。";
  }
  document.getElementById("export").addEventListener("click", () => {
    try {
      const records = {};
      for (const key of keys) {
        const value = localStorage.getItem(key);
        if (value !== null) records[key] = value;
      }
      const file = new Blob([JSON.stringify({ format: "study-learning-v1", records })], { type: "application/json" });
      const download = document.createElement("a");
      download.href = URL.createObjectURL(file);
      download.download = "学习记录-" + new URL(link.href).searchParams.get("learning") + ".json";
      download.click();
      setTimeout(() => URL.revokeObjectURL(download.href), 1000);
    } catch {
      status.textContent = "无法导出，请检查浏览器是否允许读取此页的本地存储。";
    }
  });
})();
