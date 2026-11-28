const toggleBtn = document.getElementById("theme-toggle");
const html = document.documentElement;

const saved = localStorage.getItem("theme");
if (saved) html.setAttribute("data-theme", saved);

toggleBtn.addEventListener("click", () => {
    const current = html.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
});

// ---------- People: edit form toggle ----------
function toggleEdit(personId) {
    const card = document.getElementById(`person-${personId}`);
    const viewMode = card.querySelector(".person-view");
    const editMode = card.querySelector(".person-edit");

    closeAllMenus();

    if (editMode.style.display === "none") {
        viewMode.style.display = "none";
        editMode.style.display = "flex";
    } else {
        viewMode.style.display = "flex";
        editMode.style.display = "none";
    }
}

// ---------- Generic dropdown menu (people + expenses) ----------
function toggleMenu(key) {
    const menu = document.getElementById(`menu-${key}`);
    const isOpen = menu.classList.contains("open");
    closeAllMenus();
    if (!isOpen) {
        menu.classList.add("open");
    }
}

function closeAllMenus() {
    document.querySelectorAll(".menu-dropdown").forEach(m => m.classList.remove("open"));
}

document.addEventListener("click", (e) => {
    if (!e.target.closest(".menu-wrapper")) {
        closeAllMenus();
    }
});

// ---------- Amount field: comma formatting + scroll control ----------
const amountVisible = document.getElementById("amount-visible");
const amountHidden = document.getElementById("amount-hidden");

function formatWithCommas(rawDigits) {
    if (!rawDigits) return "";
    return Number(rawDigits).toLocaleString("en-US");
}

function updateFields(rawDigits) {
    rawDigits = rawDigits.replace(/\D/g, "");
    rawDigits = rawDigits.replace(/^0+(?=\d)/, "");
    amountHidden.value = rawDigits === "" ? "0" : rawDigits;
    if (amountVisible) amountVisible.value = formatWithCommas(rawDigits);
}

if (amountVisible && amountHidden) {
    amountVisible.addEventListener("input", (e) => {
        updateFields(e.target.value);
    });

    amountVisible.addEventListener("wheel", (e) => {
        e.preventDefault();
        const current = parseInt(amountHidden.value || "0", 10);
        const step = 1000;
        let next = e.deltaY < 0 ? current + step : current - step;
        if (next < 0) next = 0;
        updateFields(String(next));
    }, { passive: false });

    updateFields((amountHidden.value || "0").replace(/\D/g, ""));
}

// ---------- Split mode logic ----------
let currentSplitMode = document.querySelector('input[name="split_mode"]:checked')
    ? document.querySelector('input[name="split_mode"]:checked').value
    : "equal";

function switchSplitMode(mode) {
    currentSplitMode = mode;

    const equalWrapper = document.getElementById("equal-amount-wrapper");
    const customWrapper = document.getElementById("custom-total-wrapper");

    document.querySelectorAll(".custom-share-input").forEach(inp => {
        inp.style.display = mode === "custom" ? "block" : "none";
    });

    if (mode === "custom") {
        if (equalWrapper) equalWrapper.style.display = "none";
        if (customWrapper) customWrapper.style.display = "block";
        syncAllShareInputsState();
        recalcCustomTotal();
    } else {
        if (equalWrapper) equalWrapper.style.display = "block";
        if (customWrapper) customWrapper.style.display = "none";
        if (amountVisible) updateFields(amountVisible.value.replace(/\D/g, ""));
    }
}

function onParticipantToggle(checkboxEl) {
    const row = checkboxEl.closest(".participant-row");
    const shareInput = row.querySelector(".custom-share-input");

    if (checkboxEl.checked) {
        shareInput.disabled = false;
    } else {
        shareInput.disabled = true;
        shareInput.value = "";
    }

    if (currentSplitMode === "custom") recalcCustomTotal();
}

function syncAllShareInputsState() {
    document.querySelectorAll(".participant-checkbox").forEach(cb => {
        const row = cb.closest(".participant-row");
        const shareInput = row.querySelector(".custom-share-input");
        shareInput.disabled = !cb.checked;
        if (!cb.checked) shareInput.value = "";
    });
}

function onCustomShareInput(inputEl) {
    const digitsOnly = inputEl.value.replace(/\D/g, "");
    inputEl.value = digitsOnly;

    if (currentSplitMode === "custom") recalcCustomTotal();
}

function recalcCustomTotal() {
    let total = 0;
    document.querySelectorAll(".participant-checkbox:checked").forEach(cb => {
        const row = cb.closest(".participant-row");
        const shareInput = row.querySelector(".custom-share-input");
        const val = parseInt((shareInput.value || "0").replace(/\D/g, ""), 10) || 0;
        total += val;
    });
    const display = document.getElementById("computed-total-display");
    if (display) display.textContent = total.toLocaleString("en-US");
    if (amountHidden) amountHidden.value = total;
}

document.addEventListener("DOMContentLoaded", () => {
    if (document.querySelectorAll(".participant-checkbox").length > 0) {
        syncAllShareInputsState();
        if (currentSplitMode === "custom") {
            recalcCustomTotal();
        }
    }
});

// ---------- Settle up: two-step confirm ----------
function toggleConfirm(key) {
    const form = document.getElementById(`confirm-form-${key}`);
    if (form) {
        form.style.display = form.style.display === "none" ? "block" : "none";
    }
}
