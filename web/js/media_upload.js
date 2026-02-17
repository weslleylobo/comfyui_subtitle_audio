import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

app.registerExtension({
  name: "seupacote.media_upload_button",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    // Identifica pelo nome da classe Python (mais robusto)
    if (nodeType.comfyClass !== "LoadMediaAudioWithPath") return; // [web:83]

    const onNodeCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const r = onNodeCreated?.apply(this, arguments);

      // Widget STRING que receberá o nome do arquivo salvo no input/
      const w = this.widgets?.find(x => x.name === "uploaded_file");
      if (!w) return r;

      const fileInput = document.createElement("input");
      fileInput.type = "file";
      fileInput.accept = "audio/*,video/*";
      fileInput.style.display = "none";
      document.body.appendChild(fileInput);

      const doUpload = async () => {
        const file = fileInput.files?.[0];
        if (!file) return;

        const body = new FormData();
        body.append("media", file);

        let resp;
        try {
          resp = await api.fetchApi("/upload/media", { method: "POST", body }); // [web:58]
        } catch (e) {
          console.error("Upload failed (network):", e);
          return;
        }

        let json = null;
        try {
          json = await resp.json();
        } catch (e) {
          console.error("Upload failed (bad json):", e);
          return;
        }

        if (!resp.ok) {
          console.error("Upload failed:", json);
          return;
        }

        if (json?.name) {
          w.value = json.name; // filename salvo no input/
          this.setDirtyCanvas(true, true);
        }
      };

      fileInput.addEventListener("change", doUpload);

      this.addWidget("button", "choose file to upload", "choose file to upload", () => {
        fileInput.value = "";
        fileInput.click();
      });

      return r;
    };
  },
});


