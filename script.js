function getQueryParam(name) {
  const url = new URL(window.location.href);
  return url.searchParams.get(name);
}

const tgid = getQueryParam("tgid");
const registerBtn = document.getElementById("registerBtn");
const statusText = document.getElementById("statusText");

if (tgid) {
  registerBtn.href = `/go?tgid=${encodeURIComponent(tgid)}`;
  statusText.textContent = `Telegram user detected: ${tgid}`;
} else {
  registerBtn.href = "#";
  registerBtn.addEventListener("click", (e) => {
    e.preventDefault();
    alert("Missing Telegram user ID in the URL.");
  });
  statusText.textContent = "No Telegram user ID found in URL.";
}