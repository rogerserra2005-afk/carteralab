// CarteraLab · desar els correus dels subscriptors en un full de càlcul de Google.
// 1. Crea un full de càlcul nou a Google Sheets (p. ex. "CarteraLab subscriptors").
// 2. Menú Extensions → Apps Script. Esborra el que hi hagi i enganxa tot aquest fitxer. Desa.
// 3. Implementa → Nova implementació → Tipus: Aplicació web.
//    Executa com a: Jo · Qui hi té accés: Qualsevol usuari. Implementa i autoritza.
// 4. Copia l'URL que acaba en /exec i, a share.streamlit.io → la teva app → ⋮ → Settings → Secrets, escriu:
//    SUBSCRIBE_URL = "https://script.google.com/macros/s/.../exec"
function doPost(e) {
  var d = JSON.parse(e.postData.contents);
  var email = String(d.correu || "").trim().toLowerCase();
  if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(email) || d.consentiment !== "sí") {
    return ContentService.createTextOutput("invalid");
  }
  var lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    var sh = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
    if (sh.getLastRow() === 0) sh.appendRow(["data", "correu", "nom", "perfil", "consentiment"]);
    var existing = sh.getLastRow() > 1 ? sh.getRange(2, 2, sh.getLastRow() - 1, 1).getValues().flat() : [];
    if (existing.indexOf(email) === -1) {
      sh.appendRow([d.data, email, String(d.nom || "").slice(0, 80), String(d.perfil || "").slice(0, 20), "sí"]);
    }
  } finally {
    lock.releaseLock();
  }
  return ContentService.createTextOutput("ok");
}
