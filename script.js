/**
 * ============================================================================
 * CampaignPilot - CMO Marketing Performance Script
 * Pure Vanilla JS (HTML / CSS / JS) applying KMIT JS & Event Handling concepts
 * ============================================================================
 */

// ----------------------------------------------------------------------------
// 1. DOM Element Selection
// ----------------------------------------------------------------------------
const statusP = document.querySelector("#statusP");
const clockP = document.querySelector("#clockP");
const networkStatus = document.querySelector("#networkStatus");
const sidebarNav = document.querySelector("#sidebarNav");

const apiUrlSelect = document.querySelector("#apiUrlSelect");
const customApiInput = document.querySelector("#customApiInput");
const rankedCallListBody = document.querySelector("#rankedCallListBody");
const exportCallListBtn = document.querySelector("#exportCallListBtn");
const callListNote = document.querySelector("#callListNote");
const predictAgeInput = document.querySelector("#predictAgeInput");
const predictJobSelect = document.querySelector("#predictJobSelect");
const predictMaritalSelect = document.querySelector("#predictMaritalSelect");
const predictEducationSelect = document.querySelector("#predictEducationSelect");
const predictContactSelect = document.querySelector("#predictContactSelect");
const predictPoutcomeSelect = document.querySelector("#predictPoutcomeSelect");
const predictOneBtn = document.querySelector("#predictOneBtn");
const predictOneResult = document.querySelector("#predictOneResult");
const validationCurveBars = document.querySelector("#validationCurveBars");
const modelComparisonBody = document.querySelector("#modelComparisonBody");
const segmentSelect = document.querySelector("#segmentSelect");
const uploadCsvBtn = document.querySelector("#uploadCsvBtn");
const csvFileInput = document.querySelector("#csvFileInput");
const loadMetricsBtn = document.querySelector("#loadMetricsBtn");
const refreshSqlBtn = document.querySelector("#refreshSqlBtn");
const reloadDatasetBtn = document.querySelector("#reloadDatasetBtn");
const metricsPanel = document.querySelector("#metricsPanel");

// RBI & Sentiment Elements
const rbiRepoDisplay = document.querySelector("#rbiRepoDisplay");
const seniorBonusBadge = document.querySelector("#seniorBonusBadge");
const sentimentBadge = document.querySelector("#sentimentBadge");
const sentimentText = document.querySelector("#sentimentText");

// KPI & Folder/Gauge Elements
const kpiTotalSpend = document.querySelector("#kpiTotalSpend");
const kpiSpendSub = document.querySelector("#kpiSpendSub");
const kpiSubs = document.querySelector("#kpiSubs");
const kpiSubsDelta = document.querySelector("#kpiSubsDelta");
const kpiDepositVol = document.querySelector("#kpiDepositVol");
const kpiEstRevenue = document.querySelector("#kpiEstRevenue");
const kpiCost = document.querySelector("#kpiCost");
const kpiCac = document.querySelector("#kpiCac");
const kpiLiftVal = document.querySelector("#kpiLiftVal");
const kpiLiftSubs = document.querySelector("#kpiLiftSubs");

const kpiRevGoalText = document.querySelector("#kpiRevGoalText");
const kpiRevGoalBar = document.querySelector("#kpiRevGoalBar");
const kpiSubsGoalText = document.querySelector("#kpiSubsGoalText");
const kpiSubsGoalBar = document.querySelector("#kpiSubsGoalBar");
const kpiCacGoalText = document.querySelector("#kpiCacGoalText");
const kpiCacGoalBar = document.querySelector("#kpiCacGoalBar");
const kpiSpendGoalText = document.querySelector("#kpiSpendGoalText");
const kpiSpendGoalBar = document.querySelector("#kpiSpendGoalBar");
const kpiLiftGoalText = document.querySelector("#kpiLiftGoalText");
const kpiLiftGoalBar = document.querySelector("#kpiLiftGoalBar");

const folderConvVal = document.querySelector("#folderConvVal");
const folderCapVal = document.querySelector("#folderCapVal");
const folderLiftVal = document.querySelector("#folderLiftVal");

const gaugeConvSub = document.querySelector("#gaugeConvSub");
const gaugeCapSub = document.querySelector("#gaugeCapSub");
const gaugeLiftSub = document.querySelector("#gaugeLiftSub");

// Spend Analytics Elements (TV/Radio, Meta, Google Ads)
const spendTvRadioInput = document.querySelector("#spendTvRadioInput");
const spendMetaInput = document.querySelector("#spendMetaInput");
const spendGoogleInput = document.querySelector("#spendGoogleInput");
const spendColumnsChart = document.querySelector("#spendColumnsChart");
const channelBarsWrapper = document.querySelector("#channelBarsWrapper");
const roasBadge = document.querySelector("#roasBadge");
const estNetRevVal = document.querySelector("#estNetRevVal");
const estTotalSpendVal = document.querySelector("#estTotalSpendVal");

// Budget & Capacity Controls
const avgDepositInput = document.querySelector("#avgDepositInput");
const costPerCallInput = document.querySelector("#costPerCallInput");
const fixedOpsInput = document.querySelector("#fixedOpsInput");
const capacitySlider = document.querySelector("#capacitySlider");
const capacityValText = document.querySelector("#capacityValText");
const cohortTotalText = document.querySelector("#cohortTotalText");
const capacityPctText = document.querySelector("#capacityPctText");
const runSimBtn = document.querySelector("#runSimBtn");
const runCurveBtn = document.querySelector("#runCurveBtn");

// Macro Stress Tester Controls (ONLY Repo Rate & CPI)
const macroPresetsContainer = document.querySelector("#macroPresetsContainer");
const simRepoRate = document.querySelector("#simRepoRate");
const macroPriceIdx = document.querySelector("#macroPriceIdx");

// Curve Chart, Export & MySQL CRUD Elements
const curveNote = document.querySelector("#curveNote");
const curveChartWrapper = document.querySelector("#curveChartWrapper");
const exportBriefBtn = document.querySelector("#exportBriefBtn");
const sqlStatsSummary = document.querySelector("#sqlStatsSummary");
const sqlHistoryList = document.querySelector("#sqlHistoryList");
const emptyHistoryMsg = document.querySelector("#emptyHistoryMsg");
const clearLocalCacheBtn = document.querySelector("#clearLocalCacheBtn");

const campaignNameInput = document.querySelector("#campaignNameInput");
const saveCampaignBtn = document.querySelector("#saveCampaignBtn");
const updateCampaignBtn = document.querySelector("#updateCampaignBtn");
const emptyCampaignsMsg = document.querySelector("#emptyCampaignsMsg");
const campaignsList = document.querySelector("#campaignsList");

const crudNameInput = document.querySelector("#crudNameInput");
const crudPhoneInput = document.querySelector("#crudPhoneInput");
const crudAgeInput = document.querySelector("#crudAgeInput");
const crudJobInput = document.querySelector("#crudJobInput");
const crudContactSelect = document.querySelector("#crudContactSelect");
const addLeadBtn = document.querySelector("#addLeadBtn");
const leadsCrudList = document.querySelector("#leadsCrudList");

// ----------------------------------------------------------------------------
// 2. Constants & Macro Scenarios
// ----------------------------------------------------------------------------
let LIVE_RBI_REPO_RATE = 5.50;
const BANK_NIM_RATE = 0.022; // 2.2% annual Net Interest Margin on term deposits
const STORAGE_KEY = "campaignpilot_cmo_prefs_v2";

const MACRO_PRESETS = {
    baseline: { repo: 5.50, priceIdx: 93.994 },
    hike:     { repo: 6.00, priceIdx: 94.465 },
    cut:      { repo: 4.75, priceIdx: 92.893 }
};

let activeCohort = [];
let lastSimData = null;
let selectedCampaignId = null;
const deletingLeadIds = new Set();
const deletingCampaignIds = new Set();

// ----------------------------------------------------------------------------
// 3. Utility Helpers & localStorage
// ----------------------------------------------------------------------------
const getActiveApiUrl = () => {
    if (apiUrlSelect.value === "custom") {
        return customApiInput.value.trim().replace(/\/+$/, "") || "https://bankcampaign.onrender.com";
    }
    return apiUrlSelect.value;
};

const formatINR = (amount) => "₹" + Math.round(amount).toLocaleString("en-IN");

const formatCompactINR = (amount) => {
    if (amount >= 10000000) return `₹${(amount / 10000000).toFixed(2)}Cr`;
    if (amount >= 100000) return `₹${(amount / 100000).toFixed(2)}L`;
    if (amount >= 1000) return `₹${(amount / 1000).toFixed(1)}K`;
    return formatINR(amount);
};

function savePrefs() {
    const prefs = {
        avgDeposit: Number(avgDepositInput.value),
        costPerCall: Number(costPerCallInput.value),
        fixedOps: Number(fixedOpsInput.value),
        spendTvRadio: Number(spendTvRadioInput.value),
        spendMeta: Number(spendMetaInput.value),
        spendGoogle: Number(spendGoogleInput.value),
        segment: segmentSelect.value
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
}

function loadPrefs() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return;
        const prefs = JSON.parse(raw);
        if (prefs.avgDeposit) avgDepositInput.value = prefs.avgDeposit;
        if (prefs.costPerCall) costPerCallInput.value = prefs.costPerCall;
        if (prefs.fixedOps !== undefined) fixedOpsInput.value = prefs.fixedOps;
        if (prefs.spendTvRadio !== undefined) spendTvRadioInput.value = prefs.spendTvRadio;
        if (prefs.spendMeta !== undefined) spendMetaInput.value = prefs.spendMeta;
        if (prefs.spendGoogle !== undefined) spendGoogleInput.value = prefs.spendGoogle;
        if (prefs.segment) segmentSelect.value = prefs.segment;
    } catch (err) {
        console.error("Failed to read preferences from localStorage:", err);
    }
}

// ----------------------------------------------------------------------------
// 4. Customer Sentiment Indicator (RBI Repo Rate + CPI + Senior Bonus)
// ----------------------------------------------------------------------------
function isSeniorCohortSelected() {
    return segmentSelect.value === "Seniors & Retirees";
}

function getEffectiveRepoRate() {
    const baseRepo = parseFloat(simRepoRate.value) || LIVE_RBI_REPO_RATE;
    return isSeniorCohortSelected() ? baseRepo + 0.50 : baseRepo;
}

function getMacroElasticityMultiplier() {
    const effectiveRepo = getEffectiveRepoRate();
    const cpi = parseFloat(macroPriceIdx.value) || 93.994;

    const rateDelta = effectiveRepo - LIVE_RBI_REPO_RATE;
    const cpiDelta = cpi - 93.994;

    const factor = 1.0 + (rateDelta * 0.20) - (cpiDelta * 0.015);
    return Math.max(0.40, Math.min(1.75, factor));
}

function getMediaSpendMultiplier() {
    const tvRadio = Math.max(0, Number(spendTvRadioInput.value) || 0);
    const meta = Math.max(0, Number(spendMetaInput.value) || 0);
    const google = Math.max(0, Number(spendGoogleInput.value) || 0);
    const totalMedia = tvRadio + meta + google;
    if (totalMedia <= 0) return 1.0;
    // Diminishing-returns brand awareness & retargeting lift (up to +25%)
    const lift = 0.25 * (1 - Math.exp(-totalMedia / 250000));
    return 1.0 + lift;
}

function getTotalConversionMultiplier() {
    return getMacroElasticityMultiplier() * getMediaSpendMultiplier();
}

function updateSentimentIndicator() {
    const baseRepo = parseFloat(simRepoRate.value) || LIVE_RBI_REPO_RATE;
    const seniorActive = isSeniorCohortSelected();
    const effectiveRepo = getEffectiveRepoRate();
    const cpi = parseFloat(macroPriceIdx.value) || 93.994;

    rbiRepoDisplay.textContent = `${effectiveRepo.toFixed(2)}%`;
    seniorBonusBadge.classList.toggle("hidden", !seniorActive);

    if (effectiveRepo >= 5.50 && cpi <= 94.5) {
        sentimentBadge.textContent = "FAVORABLE";
        sentimentBadge.className = "sentiment-badge bullish";
        sentimentText.textContent = seniorActive
            ? `${baseRepo.toFixed(2)}% + 0.50% Senior Bonus (${effectiveRepo.toFixed(2)}%) — Peak FD yield appetite`
            : `${effectiveRepo.toFixed(2)}% Repo (CPI ${cpi}) — Strong FD yield receptivity`;
    } else if (effectiveRepo >= 4.75) {
        sentimentBadge.textContent = "NEUTRAL";
        sentimentBadge.className = "sentiment-badge neutral";
        sentimentText.textContent = `${effectiveRepo.toFixed(2)}% rate (CPI ${cpi}) — Selective customer appetite`;
    } else {
        sentimentBadge.textContent = "BEARISH";
        sentimentBadge.className = "sentiment-badge bearish";
        sentimentText.textContent = `${effectiveRepo.toFixed(2)}% low yield — Lower deposit conversion velocity`;
    }
}

// ----------------------------------------------------------------------------
// 5. Build Customer Payload (Preserves baseline ML features)
// ----------------------------------------------------------------------------
function buildStressedCohort() {
    return activeCohort.map((c) => ({
        id: c.id ?? null,
        age: c.age,
        job: c.job,
        marital: c.marital,
        education: c.education,
        default: c.default,
        housing: c.housing,
        loan: c.loan,
        contact: c.contact,
        month: c.month,
        day_of_week: c.day_of_week,
        campaign: c.campaign,
        pdays: c.pdays,
        previous: c.previous,
        poutcome: c.poutcome,
        "emp.var.rate": c["emp.var.rate"],
        "cons.price.idx": c["cons.price.idx"],
        "cons.conf.idx": c["cons.conf.idx"],
        euribor3m: c.euribor3m,
        nr_employed: c.nr_employed
    }));
}

// ----------------------------------------------------------------------------
// 6. Spend Analytics & Revenue Breakdown Renderers
// ----------------------------------------------------------------------------
function renderSpendAnalytics(callOpsCost, estNetRevenue) {
    const tvRadio = Math.max(0, Number(spendTvRadioInput.value) || 0);
    const meta = Math.max(0, Number(spendMetaInput.value) || 0);
    const google = Math.max(0, Number(spendGoogleInput.value) || 0);
    const totalSpend = tvRadio + meta + google + callOpsCost;

    const channels = [
        { name: "TV / Radio", amount: tvRadio, lead: false },
        { name: "Google Ads", amount: google, lead: false },
        { name: "Meta Ads", amount: meta, lead: false },
        { name: "Call Ops", amount: callOpsCost, lead: false }
    ];

    const maxAmount = Math.max(1, ...channels.map((c) => c.amount));
    const topChannel = channels.reduce((a, b) => (a.amount >= b.amount ? a : b));
    topChannel.lead = true;

    // 1. Vertical CMO Spend Breakdown Graph (Replaces Funnel Conversion Breakdown)
    spendColumnsChart.replaceChildren();
    channels.forEach((ch, idx) => {
        const sharePct = totalSpend > 0 ? Math.round((ch.amount / totalSpend) * 100) : 0;
        const heightPct = Math.max(18, Math.round((ch.amount / maxAmount) * 100));

        const col = document.createElement("div");
        col.className = "spend-col";

        const track = document.createElement("div");
        track.className = "spend-track";

        const fill = document.createElement("div");
        fill.className = idx === 0 ? "spend-fill soft-fill" : "spend-fill";
        fill.style.height = `${heightPct}%`;

        const pctTag = document.createElement("span");
        pctTag.className = "spend-pct-tag";
        pctTag.textContent = `${sharePct}%`;

        const amtTag = document.createElement("span");
        amtTag.className = "spend-amt-tag";
        amtTag.textContent = formatCompactINR(ch.amount);

        fill.append(pctTag, amtTag);
        track.append(fill);

        const lbl = document.createElement("span");
        lbl.className = "spend-col-lbl";
        lbl.textContent = ch.name;

        col.append(track, lbl);
        spendColumnsChart.append(col);
    });

    // 2. Spend Analytics Solid Pie Chart
    channelBarsWrapper.replaceChildren();
    const pieColors = ["#7c5dfa", "#ff4820", "#0284c7", "#16a34a"];
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", "0 0 220 220");
    svg.setAttribute("class", "spend-pie-svg");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Spend Analytics Pie Chart");

    const cx = 110;
    const cy = 110;
    const r = 102;

    if (totalSpend <= 0) {
        const emptyCircle = document.createElementNS(svgNS, "circle");
        emptyCircle.setAttribute("cx", String(cx));
        emptyCircle.setAttribute("cy", String(cy));
        emptyCircle.setAttribute("r", String(r));
        emptyCircle.setAttribute("fill", "#e5e9f0");
        svg.append(emptyCircle);
    } else {
        const nonZero = channels
            .map((ch, idx) => ({ ...ch, color: pieColors[idx % pieColors.length] }))
            .filter((ch) => ch.amount > 0);

        if (nonZero.length === 1) {
            const fullCircle = document.createElementNS(svgNS, "circle");
            fullCircle.setAttribute("cx", String(cx));
            fullCircle.setAttribute("cy", String(cy));
            fullCircle.setAttribute("r", String(r));
            fullCircle.setAttribute("fill", nonZero[0].color);
            svg.append(fullCircle);
        } else {
            let startAngle = -Math.PI / 2;
            nonZero.forEach((ch) => {
                const fraction = ch.amount / totalSpend;
                const sliceAngle = fraction * 2 * Math.PI;
                const endAngle = startAngle + sliceAngle;

                const x1 = cx + r * Math.cos(startAngle);
                const y1 = cy + r * Math.sin(startAngle);
                const x2 = cx + r * Math.cos(endAngle);
                const y2 = cy + r * Math.sin(endAngle);
                const largeArc = sliceAngle > Math.PI ? 1 : 0;

                const path = document.createElementNS(svgNS, "path");
                path.setAttribute(
                    "d",
                    `M ${cx} ${cy} L ${x1.toFixed(2)} ${y1.toFixed(2)} A ${r} ${r} 0 ${largeArc} 1 ${x2.toFixed(2)} ${y2.toFixed(2)} Z`
                );
                path.setAttribute("fill", ch.color);
                path.setAttribute("stroke", "#ffffff");
                path.setAttribute("stroke-width", "2");
                svg.append(path);

                const pct = Math.round(fraction * 100);
                if (pct >= 8) {
                    const midAngle = startAngle + sliceAngle / 2;
                    const lx = cx + (r * 0.62) * Math.cos(midAngle);
                    const ly = cy + (r * 0.62) * Math.sin(midAngle);
                    const txt = document.createElementNS(svgNS, "text");
                    txt.setAttribute("x", lx.toFixed(1));
                    txt.setAttribute("y", ly.toFixed(1));
                    txt.setAttribute("text-anchor", "middle");
                    txt.setAttribute("dominant-baseline", "central");
                    txt.setAttribute("class", "pie-slice-pct");
                    txt.textContent = `${pct}%`;
                    svg.append(txt);
                }

                startAngle = endAngle;
            });
        }
    }

    const legend = document.createElement("div");
    legend.className = "spend-pie-legend";
    channels.forEach((ch, idx) => {
        const sharePct = totalSpend > 0 ? Math.round((ch.amount / totalSpend) * 100) : 0;
        const item = document.createElement("div");
        item.className = "pie-legend-item";

        const dot = document.createElement("span");
        dot.className = "pie-legend-dot";
        dot.style.backgroundColor = pieColors[idx % pieColors.length];

        const nameEl = document.createElement("span");
        nameEl.className = "pie-legend-name";
        nameEl.textContent = ch.name;

        const valEl = document.createElement("span");
        valEl.className = "pie-legend-val";
        valEl.textContent = `${sharePct}% · ${formatCompactINR(ch.amount)}`;

        item.append(dot, nameEl, valEl);
        legend.append(item);
    });

    const pieWrap = document.createElement("div");
    pieWrap.className = "spend-pie-container";
    pieWrap.append(svg, legend);
    channelBarsWrapper.append(pieWrap);

    // 3. Estimated Revenue & ROAS Summary
    const roas = totalSpend > 0 ? (estNetRevenue / totalSpend).toFixed(2) : "0.00";
    kpiTotalSpend.textContent = formatCompactINR(totalSpend);
    kpiSpendSub.textContent = `Media: ${formatCompactINR(tvRadio + meta + google)}`;
    estNetRevVal.textContent = formatINR(estNetRevenue);
    estTotalSpendVal.textContent = formatINR(totalSpend);
    roasBadge.textContent = `ROAS: ${roas}x`;
}

// ----------------------------------------------------------------------------
// 7. SVG Circular Gauge & Area Chart Renderers
// ----------------------------------------------------------------------------
function renderCircularGauge(container, percentage, strokeColor) {
    const clamped = Math.max(0, Math.min(100, percentage));
    const radius = 32;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference - (clamped / 100) * circumference;

    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", "0 0 82 82");

    const bgCircle = document.createElementNS(svgNS, "circle");
    bgCircle.setAttribute("cx", "41");
    bgCircle.setAttribute("cy", "41");
    bgCircle.setAttribute("r", String(radius));
    bgCircle.setAttribute("fill", "none");
    bgCircle.setAttribute("stroke", "#e5e9f0");
    bgCircle.setAttribute("stroke-width", "6");

    const fgCircle = document.createElementNS(svgNS, "circle");
    fgCircle.setAttribute("cx", "41");
    fgCircle.setAttribute("cy", "41");
    fgCircle.setAttribute("r", String(radius));
    fgCircle.setAttribute("fill", "none");
    fgCircle.setAttribute("stroke", strokeColor);
    fgCircle.setAttribute("stroke-width", "6");
    fgCircle.setAttribute("stroke-linecap", "round");
    fgCircle.setAttribute("stroke-dasharray", String(circumference));
    fgCircle.setAttribute("stroke-dashoffset", String(offset));
    fgCircle.setAttribute("transform", "rotate(-90 41 41)");

    const text = document.createElementNS(svgNS, "text");
    text.setAttribute("x", "41");
    text.setAttribute("y", "46");
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("font-size", "15");
    text.setAttribute("font-weight", "700");
    text.setAttribute("fill", strokeColor);
    text.textContent = `${Math.round(clamped)}%`;

    svg.append(bgCircle, fgCircle, text);
    container.replaceChildren(svg);
}

function renderAreaChart(points) {
    const svgNS = "http://www.w3.org/2000/svg";
    const width = 520;
    const height = 215;
    const padX = 40;
    const padY = 26;
    const plotW = width - padX * 2;
    const plotH = height - padY * 2;

    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const maxY = Math.max(1, ...points.map((p) => p.subs)) * 1.18;

    for (let i = 0; i <= 4; i++) {
        const y = padY + (plotH / 4) * i;
        const line = document.createElementNS(svgNS, "line");
        line.setAttribute("x1", String(padX));
        line.setAttribute("y1", String(y));
        line.setAttribute("x2", String(width - padX));
        line.setAttribute("y2", String(y));
        line.setAttribute("stroke", "#f1f5f9");
        line.setAttribute("stroke-width", "1");
        svg.append(line);

        const yVal = Math.round(maxY * (1 - i / 4));
        const lbl = document.createElementNS(svgNS, "text");
        lbl.setAttribute("x", String(padX - 8));
        lbl.setAttribute("y", String(y + 4));
        lbl.setAttribute("text-anchor", "end");
        lbl.setAttribute("font-size", "10");
        lbl.setAttribute("fill", "#9ca3af");
        lbl.textContent = String(yVal);
        svg.append(lbl);
    }

    const coords = points.map((p, idx) => {
        const x = padX + (plotW / Math.max(1, points.length - 1)) * idx;
        const y = padY + plotH - (p.subs / maxY) * plotH;
        return { x, y, ...p };
    });

    const areaPoints = [
        `${coords[0].x},${padY + plotH}`,
        ...coords.map((c) => `${c.x},${c.y}`),
        `${coords[coords.length - 1].x},${padY + plotH}`
    ].join(" ");

    const polygon = document.createElementNS(svgNS, "polygon");
    polygon.setAttribute("points", areaPoints);
    polygon.setAttribute("fill", "rgba(56, 189, 248, 0.16)");
    svg.append(polygon);

    const pathD = coords.map((c, idx) => `${idx === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");
    const path = document.createElementNS(svgNS, "path");
    path.setAttribute("d", pathD);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "#0284c7");
    path.setAttribute("stroke-width", "2.5");
    svg.append(path);

    coords.forEach((c) => {
        const dot = document.createElementNS(svgNS, "circle");
        dot.setAttribute("cx", String(c.x));
        dot.setAttribute("cy", String(c.y));
        dot.setAttribute("r", "4.5");
        dot.setAttribute("fill", "#ffffff");
        dot.setAttribute("stroke", "#0284c7");
        dot.setAttribute("stroke-width", "2.5");
        svg.append(dot);

        const valTxt = document.createElementNS(svgNS, "text");
        valTxt.setAttribute("x", String(c.x));
        valTxt.setAttribute("y", String(c.y - 10));
        valTxt.setAttribute("text-anchor", "middle");
        valTxt.setAttribute("font-size", "10");
        valTxt.setAttribute("font-weight", "700");
        valTxt.setAttribute("fill", "#111827");
        valTxt.textContent = `${c.subs} (${c.rate}%)`;
        svg.append(valTxt);

        const xTxt = document.createElementNS(svgNS, "text");
        xTxt.setAttribute("x", String(c.x));
        xTxt.setAttribute("y", String(height - 4));
        xTxt.setAttribute("text-anchor", "middle");
        xTxt.setAttribute("font-size", "10");
        xTxt.setAttribute("fill", "#6b7280");
        xTxt.textContent = `${c.pct}% (${c.calls})`;
        svg.append(xTxt);
    });

    curveChartWrapper.replaceChildren(svg);
}

// ----------------------------------------------------------------------------
// 8. MySQL Cohort, CSV Upload & Analytics Fetching
// ----------------------------------------------------------------------------
async function loadSqlCohort() {
    const apiUrl = getActiveApiUrl();
    const segment = encodeURIComponent(segmentSelect.value);
    statusP.className = "status-inline loading";
    statusP.textContent = `Loading "${segmentSelect.value}" cohort from MySQL...`;

    try {
        const res = await fetch(`${apiUrl}/customers?segment=${segment}&limit=500`);
        if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
        const data = await res.json();

        activeCohort = data.customers || [];
        const total = activeCohort.length;

        cohortTotalText.textContent = total;
        capacitySlider.max = Math.max(5, total);
        if (Number(capacitySlider.value) >= total) {
            capacitySlider.value = Math.max(5, Math.floor(total * 0.5));
        }
        updateSliderLabels();

        statusP.className = "status-inline ready";
        statusP.textContent = `Loaded ${total} records from MySQL (${segmentSelect.value}).`;

        renderLeadsCrudList();
        await Promise.all([
            runRoiSimulation(),
            analyzeDiminishingReturns(),
            fetchCampaigns(),
            fetchValidationLiftCurve(),
            fetchModelComparison()
        ]);
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Could not load MySQL cohort: ${err.message}`;
        markDataStale("DB Error");
    }
}

async function reloadDatasetFromCsv() {
    const apiUrl = getActiveApiUrl();
    reloadDatasetBtn.disabled = true;
    reloadDatasetBtn.textContent = "Training...";
    statusP.className = "status-inline loading";
    statusP.textContent = "Reloading CSV into MySQL & freshly training model...";

    try {
        const res = await fetch(`${apiUrl}/dataset/reload`, { method: "POST" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        statusP.className = "status-inline ready";
        statusP.textContent = `Reloaded (${data.rows_loaded} rows) & retrained (Accuracy: ${data.metrics?.accuracy}%).`;
        await Promise.all([loadSqlCohort(), fetchModelOverview()]);
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Dataset reload failed: ${err.message}`;
    } finally {
        reloadDatasetBtn.disabled = false;
        reloadDatasetBtn.textContent = "Reload CSV";
    }
}

async function uploadCsvFile(file) {
    if (!file) return;
    const apiUrl = getActiveApiUrl();
    uploadCsvBtn.disabled = true;
    uploadCsvBtn.textContent = "Training...";
    statusP.className = "status-inline loading";
    statusP.textContent = `Uploading "${file.name}", syncing MySQL & retraining model...`;

    try {
        const formData = new FormData();
        formData.append("file", file);

        const res = await fetch(`${apiUrl}/dataset/upload`, {
            method: "POST",
            body: formData
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);

        statusP.className = "status-inline ready";
        statusP.textContent = `Uploaded "${data.filename}" (${data.rows_loaded} rows) & retrained (Accuracy: ${data.metrics?.accuracy}%).`;
        await Promise.all([loadSqlCohort(), fetchModelOverview()]);
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `CSV upload failed: ${err.message}`;
    } finally {
        uploadCsvBtn.disabled = false;
        uploadCsvBtn.textContent = "Upload CSV";
        csvFileInput.value = "";
    }
}

function populateSegmentDropdown(summary) {
    const currentVal = segmentSelect.value;
    segmentSelect.replaceChildren();

    const allOpt = document.createElement("option");
    allOpt.value = "All";
    allOpt.textContent = `All Segments (${summary.total_customers_in_db})`;
    segmentSelect.append(allOpt);

    (summary.segments || []).forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s.segment;
        opt.textContent = `${s.segment} (${s.count})`;
        segmentSelect.append(opt);
    });

    if ([...segmentSelect.options].some((o) => o.value === currentVal)) {
        segmentSelect.value = currentVal;
    }
}

async function fetchSqlAnalytics() {
    const apiUrl = getActiveApiUrl();
    try {
        const res = await fetch(`${apiUrl}/analytics/summary`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const summary = await res.json();
        populateSegmentDropdown(summary);
        renderSqlAnalytics(summary);
    } catch (err) {
        console.error("MySQL Analytics error:", err);
    }
}

function renderSqlAnalytics(summary) {
    sqlStatsSummary.replaceChildren();

    const pills = [
        `DB Leads: ${summary.total_customers_in_db}`,
        `Predictions: ${summary.predictions.total}`,
        `Simulations: ${summary.simulations.total}`,
        `Avg Lift: +${summary.simulations.avg_ai_lift} subs`
    ];

    pills.forEach((text) => {
        const span = document.createElement("span");
        span.className = "sql-pill";
        span.textContent = text;
        sqlStatsSummary.append(span);
    });

    sqlHistoryList.replaceChildren();
    const recent = summary.recent_simulations || [];
    emptyHistoryMsg.classList.toggle("hidden", recent.length > 0);

    recent.forEach((item) => {
        const li = document.createElement("li");
        li.className = "history-item";

        const left = document.createElement("div");
        const title = document.createElement("div");
        title.className = "history-item-title";
        title.textContent = `${item.endpoint} (${item.max_calls}/${item.total_customers} calls)`;

        const sub = document.createElement("div");
        sub.className = "history-item-sub";
        sub.textContent = `${item.created_at} UTC`;
        left.append(title, sub);

        const badge = document.createElement("span");
        badge.className = "history-badge";
        badge.textContent = item.estimated_difference !== null
            ? `+${item.estimated_difference} lift`
            : `${item.expected_subscriptions} subs`;

        li.append(left, badge);
        sqlHistoryList.append(li);
    });
}

// ----------------------------------------------------------------------------
// 8B. MySQL CRUD: Campaigns & Customer Leads + CSV Brief Export
// ----------------------------------------------------------------------------
function buildCurrentCampaignPayload() {
    return {
        name: campaignNameInput.value.trim() || `Plan (${segmentSelect.value})`,
        segment: segmentSelect.value,
        tv_radio_spend: Number(spendTvRadioInput.value) || 0,
        meta_spend: Number(spendMetaInput.value) || 0,
        google_spend: Number(spendGoogleInput.value) || 0,
        avg_deposit: Number(avgDepositInput.value) || 250000,
        cost_per_call: Number(costPerCallInput.value) || 350,
        fixed_ops: Number(fixedOpsInput.value) || 0,
        max_calls: Number(capacitySlider.value) || 30,
        repo_rate: parseFloat(simRepoRate.value) || LIVE_RBI_REPO_RATE,
        cpi: parseFloat(macroPriceIdx.value) || 93.994
    };
}

async function fetchCampaigns() {
    const apiUrl = getActiveApiUrl();
    try {
        const res = await fetch(`${apiUrl}/campaigns`);
        if (!res.ok) return;
        const data = await res.json();
        renderCampaignsList(data.campaigns || []);
    } catch (err) {
        console.error("Failed to fetch campaigns:", err);
    }
}

function renderCampaignsList(campaigns) {
    campaignsList.replaceChildren();
    emptyCampaignsMsg.classList.toggle("hidden", campaigns.length > 0);

    campaigns.forEach((cp) => {
        const li = document.createElement("li");
        li.className = "history-item";
        li.dataset.id = cp.id;

        const left = document.createElement("div");
        const title = document.createElement("div");
        title.className = "history-item-title";
        title.textContent = `${cp.name} [${cp.segment}]`;

        const totalMedia = (cp.tv_radio_spend || 0) + (cp.meta_spend || 0) + (cp.google_spend || 0);
        const sub = document.createElement("div");
        sub.className = "history-item-sub";
        sub.textContent = `Media: ${formatCompactINR(totalMedia)} | Calls: ${cp.max_calls} | Repo: ${cp.repo_rate}%`;
        left.append(title, sub);

        const actions = document.createElement("div");
        actions.className = "crud-actions";

        const loadBtn = document.createElement("button");
        loadBtn.type = "button";
        loadBtn.className = "btn btn-xs btn-ghost cp-load-btn";
        loadBtn.textContent = "Load";

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-xs btn-ghost cp-del-btn";
        delBtn.textContent = "Delete";

        actions.append(loadBtn, delBtn);
        li.append(left, actions);
        li._campaignData = cp;
        campaignsList.append(li);
    });
}

async function createCampaignPlan() {
    const apiUrl = getActiveApiUrl();
    const payload = buildCurrentCampaignPayload();
    saveCampaignBtn.disabled = true;

    try {
        const res = await fetch(`${apiUrl}/campaigns`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        selectedCampaignId = data.campaign.id;
        updateCampaignBtn.classList.remove("hidden");
        statusP.className = "status-inline ready";
        statusP.textContent = `Saved campaign "${data.campaign.name}" to MySQL.`;
        await Promise.all([fetchCampaigns(), fetchSqlAnalytics()]);
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Save failed: ${err.message}`;
    } finally {
        saveCampaignBtn.disabled = false;
    }
}

async function updateSelectedCampaignPlan() {
    if (!selectedCampaignId) return;
    const apiUrl = getActiveApiUrl();
    const payload = buildCurrentCampaignPayload();
    updateCampaignBtn.disabled = true;

    try {
        const res = await fetch(`${apiUrl}/campaigns/${selectedCampaignId}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        statusP.className = "status-inline ready";
        statusP.textContent = `Updated campaign "${data.campaign.name}" in MySQL.`;
        await fetchCampaigns();
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Update failed: ${err.message}`;
    } finally {
        updateCampaignBtn.disabled = false;
    }
}

async function deleteCampaignPlan(id) {
    if (deletingCampaignIds.has(id)) return;
    deletingCampaignIds.add(id);
    const apiUrl = getActiveApiUrl();
    try {
        const res = await fetch(`${apiUrl}/campaigns/${id}`, { method: "DELETE" });
        if (res.status === 404) {
            if (selectedCampaignId === id) {
                selectedCampaignId = null;
                updateCampaignBtn.classList.add("hidden");
            }
            statusP.className = "status-inline ready";
            statusP.textContent = `Campaign #${id} was already removed; refreshed list.`;
            await Promise.all([fetchCampaigns(), fetchSqlAnalytics()]);
            return;
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        if (selectedCampaignId === id) {
            selectedCampaignId = null;
            updateCampaignBtn.classList.add("hidden");
        }
        statusP.className = "status-inline ready";
        statusP.textContent = `Deleted campaign #${id} from MySQL.`;
        await Promise.all([fetchCampaigns(), fetchSqlAnalytics()]);
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Delete failed: ${err.message}`;
    } finally {
        deletingCampaignIds.delete(id);
    }
}

function renderLeadsCrudList() {
    leadsCrudList.replaceChildren();
    activeCohort.slice(0, 8).forEach((c) => {
        const li = document.createElement("li");
        li.className = "history-item";
        li.dataset.id = c.id;
        li.dataset.contact = c.contact;

        const left = document.createElement("div");
        const title = document.createElement("div");
        title.className = "history-item-title";
        const displayName = c.name ? `${c.name} ` : "";
        title.textContent = `#${c.id} ${displayName}(${c.job}, ${c.age}y) [${c.segment}]`;

        const sub = document.createElement("div");
        sub.className = "history-item-sub";
        const phonePart = c.phone ? `Phone: ${c.phone} | ` : "";
        sub.textContent = `${phonePart}Channel: ${c.contact} | Poutcome: ${c.poutcome}`;
        left.append(title, sub);

        const actions = document.createElement("div");
        actions.className = "crud-actions";

        const toggleBtn = document.createElement("button");
        toggleBtn.type = "button";
        toggleBtn.className = "btn btn-xs btn-ghost lead-toggle-btn";
        toggleBtn.textContent = c.contact === "cellular" ? "Set Tel" : "Set Cell";

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn btn-xs btn-ghost lead-del-btn";
        delBtn.textContent = "×";

        actions.append(toggleBtn, delBtn);
        li.append(left, actions);
        leadsCrudList.append(li);
    });
}

async function addNewLead() {
    const apiUrl = getActiveApiUrl();
    const name = crudNameInput.value.trim();
    if (!name) {
        statusP.className = "status-inline error";
        statusP.textContent = "Customer Full Name is required.";
        crudNameInput.focus();
        return;
    }
    const phone = crudPhoneInput.value.trim();
    const age = parseInt(crudAgeInput.value, 10) || 35;
    const job = crudJobInput.value.trim() || "technician";
    const contact = crudContactSelect.value;
    const template = activeCohort[0] || {};

    const payload = {
        name,
        phone,
        segment: segmentSelect.value !== "All" ? segmentSelect.value : null,
        age: Math.max(17, Math.min(120, age)),
        job,
        marital: template.marital || "married",
        education: template.education || "university.degree",
        default: template.default || "no",
        housing: template.housing || "yes",
        loan: template.loan || "no",
        contact,
        month: template.month || "may",
        day_of_week: template.day_of_week || "mon",
        campaign: 1,
        pdays: 999,
        previous: 0,
        poutcome: "nonexistent",
        "emp.var.rate": template["emp.var.rate"] ?? 1.1,
        "cons.price.idx": template["cons.price.idx"] ?? 93.994,
        "cons.conf.idx": template["cons.conf.idx"] ?? -36.4,
        euribor3m: template.euribor3m ?? 4.857,
        nr_employed: template.nr_employed ?? 5191.0
    };

    addLeadBtn.disabled = true;
    try {
        const res = await fetch(`${apiUrl}/customers`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        crudNameInput.value = "";
        crudPhoneInput.value = "";
        crudAgeInput.value = "";
        crudJobInput.selectedIndex = 0;
        statusP.className = "status-inline ready";
        statusP.textContent = `Added customer "${name}" (${job}, ${age}y) to MySQL.`;
        await loadSqlCohort();
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Add lead failed: ${err.message}`;
    } finally {
        addLeadBtn.disabled = false;
    }
}

async function toggleLeadChannel(id, currentContact) {
    const apiUrl = getActiveApiUrl();
    const nextContact = currentContact === "cellular" ? "telephone" : "cellular";
    try {
        const res = await fetch(`${apiUrl}/customers/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ contact: nextContact })
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        statusP.className = "status-inline ready";
        statusP.textContent = `Updated lead #${id} channel to ${nextContact} in MySQL.`;
        await loadSqlCohort();
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Update lead failed: ${err.message}`;
    }
}

async function deleteLeadRecord(id) {
    if (deletingLeadIds.has(id)) return;
    deletingLeadIds.add(id);
    const apiUrl = getActiveApiUrl();
    try {
        const res = await fetch(`${apiUrl}/customers/${id}`, { method: "DELETE" });
        if (res.status === 404) {
            statusP.className = "status-inline ready";
            statusP.textContent = `Lead #${id} was already removed; refreshed list.`;
            await loadSqlCohort();
            return;
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        statusP.className = "status-inline ready";
        statusP.textContent = `Deleted lead #${id} from MySQL.`;
        await loadSqlCohort();
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Delete lead failed: ${err.message}`;
    } finally {
        deletingLeadIds.delete(id);
    }
}

function exportCmoBrief() {
    const rows = [
        ["Metric", "Value"],
        ["Timestamp", clockP.textContent],
        ["Cohort", segmentSelect.value],
        ["Effective RBI Repo Rate", rbiRepoDisplay.textContent],
        ["Customer Sentiment", sentimentBadge.textContent],
        ["Est. Net Revenue (2.2% NIM)", kpiEstRevenue.textContent],
        ["Gross Deposit Capital", kpiDepositVol.textContent],
        ["Expected Subscriptions", kpiSubs.textContent],
        ["Avg. CAC", kpiCac.textContent],
        ["Total Marketing Spend", kpiTotalSpend.textContent],
        ["ROAS", roasBadge.textContent],
        ["Model vs Normal Lift", `${kpiLiftVal.textContent} (${kpiLiftSubs.textContent})`],
        ["Conversion Rate", folderConvVal.textContent],
        ["TV / Radio Spend (INR)", spendTvRadioInput.value],
        ["Meta Ads Spend (INR)", spendMetaInput.value],
        ["Google Ads Spend (INR)", spendGoogleInput.value]
    ];

    const csvContent = rows
        .map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(","))
        .join("\n");

    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `campaignpilot_cmo_brief_${Date.now()}.csv`;
    link.click();
    URL.revokeObjectURL(url);
}

// ----------------------------------------------------------------------------
// 9. ROI & Strategy Comparison Simulation
// ----------------------------------------------------------------------------
async function runRoiSimulation() {
    if (activeCohort.length === 0) return;

    const apiUrl = getActiveApiUrl();
    const maxCalls = Number(capacitySlider.value);
    const stressedCustomers = buildStressedCohort();

    runSimBtn.disabled = true;
    statusP.className = "status-inline loading";
    statusP.textContent = `Simulating ${maxCalls} prioritized calls vs normal baseline...`;

    try {
        const res = await fetch(`${apiUrl}/compare-strategies`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                customers: stressedCustomers,
                max_calls: maxCalls
            })
        });

        if (!res.ok) throw new Error(`API error (${res.status}): ${res.statusText}`);
        const data = await res.json();
        if (data.error) throw new Error(data.error);

        lastSimData = data;
        const macroFactor = getTotalConversionMultiplier();
        const adjustedLift = Number((data.estimated_difference * macroFactor).toFixed(2));
        updateKpiAndGauges(data, macroFactor);

        statusP.className = "status-inline ready";
        statusP.textContent = `Model beats Normal by +${adjustedLift} subscriptions.`;
        markDataFresh();

        await fetchSqlAnalytics();
    } catch (err) {
        statusP.className = "status-inline error";
        statusP.textContent = `Simulation failed: ${err.message}`;
        markDataStale("API Error");
    } finally {
        runSimBtn.disabled = false;
    }
}

function updateKpiAndGauges(data, macroFactor = 1.0) {
    const avgDeposit = Math.max(0, Number(avgDepositInput.value) || 0);
    const costPerCall = Math.max(0, Number(costPerCallInput.value) || 0);
    const fixedOps = Math.max(0, Number(fixedOpsInput.value) || 0);

    const calls = data.calling_capacity;
    const totalCohort = data.total_customers;
    const aiSubs = Math.min(calls, data.AI_strategy.expected_subscriptions * macroFactor);
    const randomSubs = Math.min(calls, data.Random_strategy.expected_subscriptions * macroFactor);
    const liftSubs = aiSubs - randomSubs;

    const convRate = calls > 0 ? (aiSubs / calls) * 100 : 0;
    const capPct = totalCohort > 0 ? (calls / totalCohort) * 100 : 0;
    const liftRelPct = randomSubs > 0 ? ((aiSubs - randomSubs) / randomSubs) * 100 : 0;

    const grossDeposit = aiSubs * avgDeposit;
    const estNetRevenue = grossDeposit * BANK_NIM_RATE;
    const totalCallCost = fixedOps + (calls * costPerCall);
    const cac = aiSubs > 0 ? totalCallCost / aiSubs : 0;
    const liftValue = liftSubs * avgDeposit;

    // Targets for Goal Context (Mistake 2 Fix: Always show vs goal + vs prior)
    const revTarget = Math.max(50000, calls * 0.25 * avgDeposit * BANK_NIM_RATE);
    const revGoalPct = Math.round((estNetRevenue / revTarget) * 100);
    const subsTarget = Math.max(1, calls * 0.25);
    const subsGoalPct = Math.round((aiSubs / subsTarget) * 100);
    const cacTarget = 5000;
    const cacEfficiencyPct = cac > 0 ? Math.min(100, Math.round((cacTarget / cac) * 100)) : 0;

    const tvRadio = Math.max(0, Number(spendTvRadioInput.value) || 0);
    const meta = Math.max(0, Number(spendMetaInput.value) || 0);
    const google = Math.max(0, Number(spendGoogleInput.value) || 0);
    const totalSpend = tvRadio + meta + google + totalCallCost;
    const roasVal = totalSpend > 0 ? (estNetRevenue / totalSpend) : 0;

    // 1. Est. Net Revenue (Headline)
    kpiEstRevenue.textContent = formatCompactINR(estNetRevenue);
    kpiDepositVol.textContent = `Gross Deposit: ${formatCompactINR(grossDeposit)}`;
    kpiRevGoalText.textContent = `${revGoalPct}% to target (${formatCompactINR(revTarget)})`;
    kpiRevGoalBar.style.width = `${Math.min(100, revGoalPct)}%`;

    // 2. Expected Subscriptions
    kpiSubs.textContent = aiSubs.toFixed(2);
    kpiSubsDelta.textContent = `${liftRelPct >= 0 ? "▲" : "▼"} ${Math.abs(liftRelPct).toFixed(1)}% vs normal`;
    kpiSubsGoalText.textContent = `${subsGoalPct}% to target (${subsTarget.toFixed(1)})`;
    kpiSubsGoalBar.style.width = `${Math.min(100, subsGoalPct)}%`;

    // 3. Avg CAC
    kpiCac.textContent = formatINR(cac);
    kpiCost.textContent = `Call Ops: ${formatINR(totalCallCost)}`;
    kpiCacGoalText.textContent = cac <= cacTarget ? `On target (≤ ${formatINR(cacTarget)})` : `Over target (≤ ${formatINR(cacTarget)})`;
    kpiCacGoalBar.style.width = `${cacEfficiencyPct}%`;

    // 4. Total Marketing Spend
    kpiSpendGoalText.textContent = `ROAS: ${roasVal.toFixed(2)}x (Target ≥ 1.0x)`;
    kpiSpendGoalBar.style.width = `${Math.min(100, Math.round(roasVal * 50))}%`;

    // 5. Model vs Normal Lift
    kpiLiftVal.textContent = (liftValue >= 0 ? "+" : "") + formatCompactINR(liftValue);
    kpiLiftSubs.textContent = `${liftSubs >= 0 ? "+" : ""}${liftSubs.toFixed(2)} extra deposits`;
    kpiLiftGoalText.textContent = `${Math.max(0, Math.round(liftRelPct))}% efficiency gain`;
    kpiLiftGoalBar.style.width = `${Math.min(100, Math.max(0, Math.round(liftRelPct)))}%`;

    folderConvVal.textContent = `${Math.round(convRate)}%`;
    folderCapVal.textContent = `${Math.round(capPct)}%`;
    folderLiftVal.textContent = `${Math.max(0, Math.round(liftRelPct))}%`;

    gaugeConvSub.textContent = `${aiSubs.toFixed(1)} subs / ${calls} calls`;
    gaugeCapSub.textContent = `${calls} / ${totalCohort} leads`;
    gaugeLiftSub.textContent = calls >= totalCohort
        ? "All leads called (100%)"
        : `+${liftRelPct.toFixed(1)}% vs normal`;

    renderSpendAnalytics(totalCallCost, estNetRevenue);
    renderRankedCallList(data, macroFactor);
}

let lastRankedRows = [];

function renderRankedCallList(data, macroFactor = 1.0) {
    if (!rankedCallListBody) return;
    const selected = data?.AI_strategy?.selected_customers || [];
    const avgDeposit = Math.max(0, Number(avgDepositInput.value) || 0);
    const costPerCall = Math.max(0, Number(costPerCallInput.value) || 0);

    lastRankedRows = selected.map((item, idx) => {
        const cust = activeCohort[item.customer_number - 1] || {};
        const probPct = Math.min(100, item.subscription_probability * macroFactor);
        const expProfit = ((probPct / 100) * avgDeposit * BANK_NIM_RATE) - costPerCall;
        return {
            rank: idx + 1,
            id: cust.id ?? item.customer_number,
            name: cust.name || `Lead #${cust.id ?? item.customer_number}`,
            segment: cust.segment || "Unknown",
            probPct: Number(probPct.toFixed(2)),
            expProfit: Math.round(expProfit)
        };
    });

    rankedCallListBody.replaceChildren();
    if (lastRankedRows.length === 0) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td colspan="6" class="empty-note">No prioritized leads available.</td>`;
        rankedCallListBody.append(tr);
        return;
    }

    lastRankedRows.slice(0, 50).forEach((row) => {
        const tr = document.createElement("tr");
        const profitPrefix = row.expProfit >= 0 ? "+" : "";
        [
            `#${row.rank}`,
            row.id,
            row.name,
            row.segment,
            `${row.probPct.toFixed(1)}%`,
            `${profitPrefix}${formatINR(row.expProfit)}`
        ].forEach((val) => {
            const td = document.createElement("td");
            td.textContent = val;
            tr.append(td);
        });
        rankedCallListBody.append(tr);
    });

    if (callListNote) {
        const breakEvenPct = avgDeposit > 0 ? ((costPerCall / (avgDeposit * BANK_NIM_RATE)) * 100).toFixed(1) : "0.0";
        callListNote.textContent = `Showing top ${Math.min(50, lastRankedRows.length)} of ${lastRankedRows.length} calls (break-even prob: ${breakEvenPct}%)`;
    }
}

function exportRankedCallListCsv() {
    if (!lastRankedRows.length) return;
    const header = ["Rank", "Customer ID", "Name", "Segment", "Probability (%)", "Expected Profit (INR)"];
    const lines = [
        header,
        ...lastRankedRows.map((r) => [r.rank, r.id, r.name, r.segment, r.probPct, r.expProfit])
    ];
    const csv = lines.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `campaignpilot_ranked_call_list_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
}

async function scoreSingleCustomer() {
    if (!predictOneBtn || !predictOneResult) return;
    const apiUrl = getActiveApiUrl();
    const template = activeCohort[0] || {};
    const payload = {
        age: Math.max(17, Math.min(120, parseInt(predictAgeInput.value, 10) || 35)),
        job: predictJobSelect.value,
        marital: predictMaritalSelect.value,
        education: predictEducationSelect.value,
        default: template.default || "no",
        housing: template.housing || "yes",
        loan: template.loan || "no",
        contact: predictContactSelect.value,
        month: template.month || "may",
        day_of_week: template.day_of_week || "mon",
        campaign: 2,
        pdays: 999,
        previous: 0,
        poutcome: predictPoutcomeSelect.value,
        "emp.var.rate": template["emp.var.rate"] ?? 1.1,
        "cons.price.idx": template["cons.price.idx"] ?? 93.994,
        "cons.conf.idx": template["cons.conf.idx"] ?? -36.4,
        euribor3m: template.euribor3m ?? 4.857,
        nr_employed: template.nr_employed ?? 5191.0
    };

    predictOneBtn.disabled = true;
    predictOneResult.textContent = "Scoring customer...";
    try {
        const res = await fetch(`${apiUrl}/predict`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        predictOneResult.textContent = `Prediction: ${data.prediction} — Subscription Probability: ${data.subscription_probability}%`;
    } catch (err) {
        predictOneResult.textContent = `Prediction failed: ${err.message}`;
    } finally {
        predictOneBtn.disabled = false;
    }
}

async function fetchValidationLiftCurve() {
    if (!validationCurveBars) return;
    const apiUrl = getActiveApiUrl();
    const seg = encodeURIComponent(segmentSelect.value);
    try {
        const res = await fetch(`${apiUrl}/validation/lift-curve?segment=${seg}&limit=500`);
        if (!res.ok) return;
        const data = await res.json();
        const curve = data.curve || [];
        const summaryNote = document.querySelector("#validationSummaryNote");
        const top10 = curve.find((pt) => pt.share_pct === 10);
        if (summaryNote) {
            if (top10) {
                const suffix = data.outcome_source === "estimated" ? " (estimated from model scores)" : "";
                summaryNote.textContent = `Calling only the Top 10% catches ${top10.model_capture_pct}% of all subscribers (vs 10% random)${suffix}.`;
            } else {
                summaryNote.textContent = "No outcome data available for this cohort.";
            }
        }
        validationCurveBars.replaceChildren();
        curve.filter((pt) => [10, 20, 30, 50, 100].includes(pt.share_pct)).forEach((pt) => {
            const row = document.createElement("div");
            row.className = "val-bar-row";
            const lbl = document.createElement("span");
            lbl.className = "val-bar-lbl";
            lbl.textContent = `Top ${pt.share_pct}%`;
            const track = document.createElement("div");
            track.className = "val-bar-track";
            const randomFill = document.createElement("div");
            randomFill.className = "val-bar-random";
            randomFill.style.width = `${Math.min(100, pt.random_capture_pct)}%`;
            const fill = document.createElement("div");
            fill.className = "val-bar-fill";
            fill.style.width = `${Math.min(100, pt.model_capture_pct)}%`;
            track.append(fill, randomFill);
            const stat = document.createElement("span");
            stat.className = "val-bar-stat";
            stat.textContent = `${pt.model_capture_pct}% caught · ${pt.response_rate_pct}% hit`;
            row.append(lbl, track, stat);
            validationCurveBars.append(row);
        });
    } catch {
        // Non-critical validation widget
    }
}

async function fetchModelComparison() {
    if (!modelComparisonBody) return;
    const apiUrl = getActiveApiUrl();
    try {
        const res = await fetch(`${apiUrl}/model-comparison`);
        if (!res.ok) return;
        const data = await res.json();
        const models = data.models || [];
        modelComparisonBody.replaceChildren();
        models.forEach((m) => {
            const tr = document.createElement("tr");
            [
                m.model_name,
                `${m.accuracy}%`,
                `${m.precision}%`,
                `${m.recall}%`,
                `${m.f1_score}%`
            ].forEach((val) => {
                const td = document.createElement("td");
                td.textContent = val;
                tr.append(td);
            });
            modelComparisonBody.append(tr);
        });
    } catch {
        // Ignore if unavailable
    }
}

// ----------------------------------------------------------------------------
// 10. Diminishing Returns Curve
// ----------------------------------------------------------------------------
async function analyzeDiminishingReturns() {
    if (activeCohort.length < 4) return;

    const apiUrl = getActiveApiUrl();
    const stressedCustomers = buildStressedCohort();
    const total = stressedCustomers.length;
    const tiers = [0.25, 0.50, 0.75, 1.0].map((pct) => ({
        pct: Math.round(pct * 100),
        calls: Math.max(1, Math.round(total * pct))
    }));

    runCurveBtn.disabled = true;

    try {
        const results = await Promise.all(
            tiers.map((tier) =>
                fetch(`${apiUrl}/campaign-simulator`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        customers: stressedCustomers,
                        max_calls: tier.calls,
                        log_run: false
                    })
                }).then((r) => {
                    if (!r.ok) throw new Error(`HTTP ${r.status}`);
                    return r.json();
                })
            )
        );

        const macroFactor = getTotalConversionMultiplier();
        const points = results.map((res, idx) => {
            const tier = tiers[idx];
            const adjSubs = Number(Math.min(tier.calls, res.expected_subscriptions * macroFactor).toFixed(2));
            return {
                pct: tier.pct,
                calls: tier.calls,
                subs: adjSubs,
                rate: ((adjSubs / tier.calls) * 100).toFixed(1)
            };
        });

        renderAreaChart(points);
        await fetchSqlAnalytics();
    } catch (err) {
        curveNote.textContent = `Could not compute diminishing returns: ${err.message}`;
    } finally {
        runCurveBtn.disabled = false;
    }
}

// ----------------------------------------------------------------------------
// 11. Model Governance & Audit
// ----------------------------------------------------------------------------
async function fetchModelOverview() {
    const apiUrl = getActiveApiUrl();
    loadMetricsBtn.disabled = true;
    loadMetricsBtn.textContent = "Auditing...";

    try {
        const results = await Promise.allSettled([
            fetch(`${apiUrl}/model-info`).then((r) => {
                if (!r.ok) throw new Error(`HTTP ${r.status}`);
                return r.json();
            }),
            fetch(`${apiUrl}/model-metrics`).then((r) => {
                if (!r.ok) throw new Error(`HTTP ${r.status}`);
                return r.json();
            })
        ]);

        metricsPanel.replaceChildren();
        const [infoRes, metricsRes] = results;

        if (metricsRes.status === "fulfilled") {
            const m = metricsRes.value;
            createMetricStat("Accuracy", `${m.accuracy}%`);
            createMetricStat("Precision", `${m.precision}%`);
            createMetricStat("Recall", `${m.recall}%`);
            createMetricStat("F1-Score", `${m.f1_score}%`);
        }

        if (infoRes.status === "fulfilled") {
            const info = infoRes.value;
            createMetricStat("Model", info.model_name || "Random Forest");
            createMetricStat("Features", info.number_of_features || 62);
            createMetricStat("Leakage Guard", `Excl: ${(info.excluded_features || []).join(", ")}`);
        }
    } finally {
        loadMetricsBtn.disabled = false;
        loadMetricsBtn.textContent = "Run Audit (M)";
    }
}

function createMetricStat(label, value) {
    const div = document.createElement("div");
    div.className = "metric-stat";

    const valSpan = document.createElement("span");
    valSpan.className = "metric-val";
    valSpan.textContent = value;

    const lblSpan = document.createElement("span");
    lblSpan.className = "metric-lbl";
    lblSpan.textContent = label;

    div.append(valSpan, lblSpan);
    metricsPanel.append(div);
}

// ----------------------------------------------------------------------------
// 12. Event Listeners & Top Pill Navigation
// ----------------------------------------------------------------------------
function updateSliderLabels() {
    const val = Number(capacitySlider.value);
    const total = Math.max(1, activeCohort.length);
    capacityValText.textContent = val;
    capacityPctText.textContent = `${Math.round((val / total) * 100)}%`;
}

sidebarNav.addEventListener("click", (event) => {
    const btn = event.target.closest(".pill-tab");
    if (!btn) return;

    document.querySelectorAll(".pill-tab").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    const target = document.querySelector(`#${btn.dataset.target}`);
    if (target) {
        if (target.tagName === "DETAILS") {
            target.open = true;
        }
        target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
});

capacitySlider.addEventListener("input", updateSliderLabels);

[avgDepositInput, costPerCallInput, fixedOpsInput].forEach((input) => {
    input.addEventListener("input", () => {
        savePrefs();
        if (lastSimData) {
            updateKpiAndGauges(lastSimData, getTotalConversionMultiplier());
        }
    });
    input.addEventListener("change", () => {
        savePrefs();
        runRoiSimulation();
    });
});

[spendTvRadioInput, spendMetaInput, spendGoogleInput].forEach((input) => {
    input.addEventListener("input", () => {
        savePrefs();
        if (lastSimData) {
            updateKpiAndGauges(lastSimData, getTotalConversionMultiplier());
        }
    });
    input.addEventListener("change", () => {
        analyzeDiminishingReturns();
    });
});

segmentSelect.addEventListener("change", () => {
    savePrefs();
    updateSentimentIndicator();
    loadSqlCohort();
});

uploadCsvBtn.addEventListener("click", () => csvFileInput.click());
csvFileInput.addEventListener("change", (event) => {
    const file = event.target.files[0];
    if (file) uploadCsvFile(file);
});

apiUrlSelect.addEventListener("change", () => {
    if (apiUrlSelect.value === "custom") {
        customApiInput.classList.remove("hidden");
        customApiInput.focus();
    } else {
        customApiInput.classList.add("hidden");
        loadSqlCohort();
    }
});

runSimBtn.addEventListener("click", () => {
    runRoiSimulation();
    analyzeDiminishingReturns();
});
runCurveBtn.addEventListener("click", analyzeDiminishingReturns);
loadMetricsBtn.addEventListener("click", fetchModelOverview);
refreshSqlBtn.addEventListener("click", fetchSqlAnalytics);
reloadDatasetBtn.addEventListener("click", reloadDatasetFromCsv);
exportBriefBtn.addEventListener("click", exportCmoBrief);
if (exportCallListBtn) exportCallListBtn.addEventListener("click", exportRankedCallListCsv);
if (predictOneBtn) predictOneBtn.addEventListener("click", scoreSingleCustomer);

saveCampaignBtn.addEventListener("click", createCampaignPlan);
updateCampaignBtn.addEventListener("click", updateSelectedCampaignPlan);
addLeadBtn.addEventListener("click", addNewLead);

campaignsList.addEventListener("click", (event) => {
    const li = event.target.closest("li");
    if (!li) return;
    const id = Number(li.dataset.id);

    if (event.target.closest(".cp-del-btn")) {
        deleteCampaignPlan(id);
        return;
    }

    if (event.target.closest(".cp-load-btn") && li._campaignData) {
        const cp = li._campaignData;
        selectedCampaignId = cp.id;
        campaignNameInput.value = cp.name;
        spendTvRadioInput.value = cp.tv_radio_spend;
        spendMetaInput.value = cp.meta_spend;
        spendGoogleInput.value = cp.google_spend;
        avgDepositInput.value = cp.avg_deposit;
        costPerCallInput.value = cp.cost_per_call;
        fixedOpsInput.value = cp.fixed_ops;
        simRepoRate.value = Number(cp.repo_rate).toFixed(2);
        macroPriceIdx.value = cp.cpi;
        updateCampaignBtn.classList.remove("hidden");
        if ([...segmentSelect.options].some((o) => o.value === cp.segment)) {
            segmentSelect.value = cp.segment;
        }
        capacitySlider.value = cp.max_calls;
        updateSentimentIndicator();
        loadSqlCohort();
    }
});

leadsCrudList.addEventListener("click", (event) => {
    const li = event.target.closest("li");
    if (!li) return;
    const id = Number(li.dataset.id);

    if (event.target.closest(".lead-del-btn")) {
        deleteLeadRecord(id);
        return;
    }
    if (event.target.closest(".lead-toggle-btn")) {
        toggleLeadChannel(id, li.dataset.contact);
    }
});

macroPresetsContainer.addEventListener("click", (event) => {
    const btn = event.target.closest(".preset-btn");
    if (!btn) return;

    const preset = MACRO_PRESETS[btn.dataset.macro];
    if (!preset) return;

    document.querySelectorAll("#macroPresetsContainer .preset-btn").forEach((b) => {
        b.classList.remove("active-preset");
    });
    btn.classList.add("active-preset");

    simRepoRate.value = preset.repo.toFixed(2);
    macroPriceIdx.value = preset.priceIdx;

    updateSentimentIndicator();
    runRoiSimulation();
    analyzeDiminishingReturns();
});

[simRepoRate, macroPriceIdx].forEach((input) => {
    input.addEventListener("input", () => {
        updateSentimentIndicator();
        if (lastSimData) {
            updateKpiAndGauges(lastSimData, getTotalConversionMultiplier());
        }
    });
    input.addEventListener("change", () => {
        runRoiSimulation();
        analyzeDiminishingReturns();
    });
});

clearLocalCacheBtn.addEventListener("click", () => {
    localStorage.removeItem(STORAGE_KEY);
    avgDepositInput.value = 250000;
    costPerCallInput.value = 350;
    fixedOpsInput.value = 25000;
    spendTvRadioInput.value = 150000;
    spendMetaInput.value = 95000;
    spendGoogleInput.value = 120000;
    simRepoRate.value = LIVE_RBI_REPO_RATE.toFixed(2);
    macroPriceIdx.value = 93.994;
    updateSentimentIndicator();
    runRoiSimulation();
    analyzeDiminishingReturns();
});

function onKey(keyName, action) {
    document.addEventListener("keydown", (event) => {
        if (event.target.tagName === "INPUT" || event.target.tagName === "SELECT") {
            if (event.key === "Escape") event.target.blur();
            return;
        }
        if (event.key === keyName || event.key.toLowerCase() === keyName.toLowerCase()) {
            action(event);
        }
    });
}

onKey("r", () => {
    if (!runSimBtn.disabled) {
        runRoiSimulation();
        analyzeDiminishingReturns();
    }
});
onKey("m", () => {
    if (!loadMetricsBtn.disabled) fetchModelOverview();
});
onKey("Escape", () => clearLocalCacheBtn.click());

// ----------------------------------------------------------------------------
// 13. Single Freshness Timestamp (Data as of YYYY-MM-DD HH:MM) & Startup
// ----------------------------------------------------------------------------
let lastFreshTimestamp = null;

function formatAsOfTimestamp(date) {
    const pad = (n) => String(n).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function markDataFresh() {
    lastFreshTimestamp = Date.now();
    clockP.textContent = `Data as of ${formatAsOfTimestamp(new Date())}`;
    clockP.classList.remove("stale");
    if (navigator.onLine) {
        networkStatus.textContent = "";
        networkStatus.className = "net-dot online";
        networkStatus.setAttribute("aria-label", "Live");
        networkStatus.title = "Live";
    }
}

function markDataStale(reason = "Stale") {
    clockP.classList.add("stale");
    const isFailed = /error|offline|fail/i.test(reason);
    networkStatus.textContent = "";
    networkStatus.className = isFailed ? "net-dot failed" : "net-dot stale";
    networkStatus.setAttribute("aria-label", reason);
    networkStatus.title = reason;
}

function checkFreshness() {
    if (!navigator.onLine) {
        markDataStale("Offline");
        return;
    }
    if (lastFreshTimestamp && (Date.now() - lastFreshTimestamp) > 5 * 60 * 1000) {
        markDataStale("Stale (>5m)");
    }
}

setInterval(checkFreshness, 30000);
window.addEventListener("online", () => markDataFresh());
window.addEventListener("offline", () => markDataStale("Offline"));

async function fetchLiveRbiRate() {
    const apiUrl = getActiveApiUrl();
    try {
        const res = await fetch(`${apiUrl}/macro/rbi-rate`);
        if (!res.ok) return;
        const data = await res.json();
        if (typeof data.repo_rate === "number" && Number.isFinite(data.repo_rate)) {
            LIVE_RBI_REPO_RATE = data.repo_rate;
            MACRO_PRESETS.baseline.repo = data.repo_rate;
            simRepoRate.value = data.repo_rate.toFixed(2);
            const baselineBtn = document.querySelector('#macroPresetsContainer [data-macro="baseline"]');
            if (baselineBtn) {
                baselineBtn.textContent = `Baseline (${data.repo_rate.toFixed(2)}%)`;
            }
            updateSentimentIndicator();
        }
    } catch {
        // Keep fallback 5.50% if offline
    }
}

loadPrefs();
updateSentimentIndicator();
fetchLiveRbiRate().finally(() => {
    loadSqlCohort();
});
