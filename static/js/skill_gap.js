/**
 * SkillBridge - Module 2: Skill Gap Analysis Dashboard Interactivity
 *
 * Responsibilities:
 * - Manage removable learner skill tags (case-insensitive deduplication).
 * - Support comma-separated pasting and Enter-to-add workflows.
 * - Sync career selection between the dropdown and sidebar shortcuts.
 * - Call POST /api/skill-gap/analyze and render updated results safely.
 */

(function () {
    "use strict";

    // Safely load initial JSON data passed by Flask.
    const bootstrapElement = document.getElementById("skillGapBootstrap");
    if (!bootstrapElement) {
        return;
    }
    const bootstrap = JSON.parse(bootstrapElement.textContent);

    const careers = bootstrap.careers || [];
    const careerMap = new Map(careers.map((career) => [career.name, career]));
    const analyzeUrl = bootstrap.analyzeUrl;
    const sampleProfile = bootstrap.sampleProfile;

    // Client-side state for learner skills (preserves readable label order).
    let learnerSkills = Array.isArray(bootstrap.initialAnalysis.existing_skills)
        ? [...bootstrap.initialAnalysis.existing_skills]
        : [];
    let currentAnalysis = bootstrap.initialAnalysis;
    let latestRequestId = 0;

    // Cached DOM references.
    const sidebar = document.getElementById("sidebar");
    const sidebarOverlay = document.getElementById("sidebarOverlay");
    const mobileMenuBtn = document.getElementById("mobileMenuBtn");

    const form = document.getElementById("skillGapForm");
    const roleSelect = document.getElementById("targetRoleSelect");
    const roleDescription = document.getElementById("roleDescription");
    const skillInput = document.getElementById("skillInput");
    const tagInputContainer = document.getElementById("tagInputContainer");
    const skillTags = document.getElementById("skillTags");
    const quickAddList = document.getElementById("quickAddList");
    const careerShortcuts = document.querySelectorAll(".career-shortcut");

    const loadSampleBtn = document.getElementById("loadSampleBtn");
    const clearAllBtn = document.getElementById("clearAllBtn");
    const addTypedBtn = document.getElementById("addTypedBtn");
    const analyzeBtn = document.getElementById("analyzeBtn");
    const btnSpinner = document.getElementById("btnSpinner");
    const analyzeBtnText = document.getElementById("analyzeBtnText");

    const alertBanner = document.getElementById("alertBanner");
    let alertTimeout = null;

    // Summary KPI elements.
    const summaryRole = document.getElementById("summaryRole");
    const summaryCategory = document.getElementById("summaryCategory");
    const summaryCoverage = document.getElementById("summaryCoverage");
    const summaryFormula = document.getElementById("summaryFormula");
    const summaryMatchedCount = document.getElementById("summaryMatchedCount");
    const summaryMissingCount = document.getElementById("summaryMissingCount");

    // Overview elements.
    const coverageRoleName = document.getElementById("coverageRoleName");
    const readinessBadge = document.getElementById("readinessBadge");
    const progressPercentText = document.getElementById("progressPercentText");
    const coverageProgressBar = document.getElementById("coverageProgressBar");
    const coverageProgressFill = document.getElementById("coverageProgressFill");
    const formulaBreakdown = document.getElementById("formulaBreakdown");

    const existingCountBadge = document.getElementById("existingCountBadge");
    const existingSkillsList = document.getElementById("existingSkillsList");
    const requiredCountBadge = document.getElementById("requiredCountBadge");
    const requiredSkillsChecklist = document.getElementById("requiredSkillsChecklist");

    // Detailed result cards.
    const matchedCountBadge = document.getElementById("matchedCountBadge");
    const matchedSkillsList = document.getElementById("matchedSkillsList");
    const missingCountBadge = document.getElementById("missingCountBadge");
    const missingSkillsList = document.getElementById("missingSkillsList");
    const additionalCountBadge = document.getElementById("additionalCountBadge");
    const additionalSkillsList = document.getElementById("additionalSkillsList");
    const navRecommendationsLink = document.getElementById("navRecommendationsLink");
    const navProgressLink = document.getElementById("navProgressLink");
    const goToRecommendationsBtn = document.getElementById("goToRecommendationsBtn");
    const activeStudentId = new URLSearchParams(window.location.search).get("student_id") || "";

    function normalizeSkill(value) {
        return value.trim().replace(/\s+/g, " ").toLowerCase();
    }

    function isValidSkill(value) {
        return value.length > 0 && value.length <= 60 && /\p{L}/u.test(value);
    }

    function showAlert(message, type = "info") {
        if (alertTimeout) {
            clearTimeout(alertTimeout);
        }
        alertBanner.textContent = message;
        alertBanner.className = `alert-banner alert-${type}`;
        alertBanner.hidden = false;

        if (type !== "error") {
            alertTimeout = setTimeout(() => {
                alertBanner.hidden = true;
            }, 4200);
        }
    }

    function hideAlert() {
        if (alertTimeout) {
            clearTimeout(alertTimeout);
        }
        alertBanner.hidden = true;
    }

    /**
     * Add one or more comma-separated skills into the tag list.
     * Skips empty, invalid, and case-insensitive duplicate entries.
     */
    function addSkillsFromText(rawText) {
        if (!rawText || !rawText.trim()) {
            return { added: 0, duplicates: 0, invalid: 0 };
        }

        const existingKeys = new Set(learnerSkills.map(normalizeSkill));
        const parts = rawText.split(",");
        let added = 0;
        let duplicates = 0;
        let invalid = 0;

        parts.forEach((part) => {
            const cleaned = part.trim().replace(/\s+/g, " ");
            if (!cleaned) {
                return;
            }
            if (!isValidSkill(cleaned)) {
                invalid += 1;
                return;
            }
            const key = normalizeSkill(cleaned);
            if (existingKeys.has(key)) {
                duplicates += 1;
                return;
            }
            existingKeys.add(key);
            learnerSkills.push(cleaned);
            added += 1;
        });

        renderSkillTags();
        renderQuickAddChips();

        if (duplicates > 0 || invalid > 0) {
            const notes = [];
            if (duplicates > 0) {
                notes.push(`${duplicates} duplicate skill${duplicates > 1 ? "s" : ""} skipped`);
            }
            if (invalid > 0) {
                notes.push(`${invalid} invalid entr${invalid > 1 ? "ies" : "y"} ignored`);
            }
            showAlert(notes.join(" · "), "warning");
        }

        return { added, duplicates, invalid };
    }

    function removeSkillByIndex(index) {
        learnerSkills.splice(index, 1);
        renderSkillTags();
        renderQuickAddChips();
    }

    function renderSkillTags() {
        skillTags.innerHTML = "";
        learnerSkills.forEach((skill, index) => {
            const tag = document.createElement("span");
            tag.className = "skill-tag";

            const label = document.createElement("span");
            label.textContent = skill;

            const removeBtn = document.createElement("button");
            removeBtn.type = "button";
            removeBtn.className = "tag-remove";
            removeBtn.setAttribute("aria-label", `Remove ${skill}`);
            removeBtn.textContent = "×";
            removeBtn.addEventListener("click", () => {
                removeSkillByIndex(index);
                runAnalysis();
            });

            tag.appendChild(label);
            tag.appendChild(removeBtn);
            skillTags.appendChild(tag);
        });
    }

    function renderRoleDetails() {
        const selectedRole = roleSelect.value;
        const career = careerMap.get(selectedRole);

        if (career) {
            roleDescription.textContent = career.description;
        } else {
            roleDescription.textContent = "";
        }

        careerShortcuts.forEach((btn) => {
            btn.classList.toggle("selected", btn.dataset.career === selectedRole);
        });

        renderQuickAddChips();
    }

    function renderQuickAddChips() {
        quickAddList.innerHTML = "";
        const career = careerMap.get(roleSelect.value);
        if (!career) {
            return;
        }

        const existingKeys = new Set(learnerSkills.map(normalizeSkill));

        career.required_skills.forEach((skill) => {
            const isAdded = existingKeys.has(normalizeSkill(skill));
            const chip = document.createElement("button");
            chip.type = "button";
            chip.className = `quick-add-chip${isAdded ? " added" : ""}`;
            chip.disabled = isAdded;
            chip.textContent = isAdded ? `✓ ${skill}` : `+ ${skill}`;

            if (!isAdded) {
                chip.addEventListener("click", () => {
                    learnerSkills.push(skill);
                    renderSkillTags();
                    renderQuickAddChips();
                    runAnalysis();
                });
            }

            quickAddList.appendChild(chip);
        });
    }

    function renderChipList(container, skills, chipClass, emptyMessage) {
        container.innerHTML = "";
        if (!skills || skills.length === 0) {
            const empty = document.createElement("p");
            empty.className = "empty-state";
            empty.textContent = emptyMessage;
            container.appendChild(empty);
            return;
        }

        skills.forEach((skill) => {
            const chip = document.createElement("span");
            chip.className = `skill-chip ${chipClass}`;
            chip.textContent = skill;
            container.appendChild(chip);
        });
    }

    function getCoverageTier(percent) {
        if (percent >= 80) {
            return { fillClass: "tier-high", badgeClass: "readiness-high", label: percent === 100 ? "Role Ready!" : "Almost Ready" };
        }
        if (percent >= 40) {
            return { fillClass: "tier-mid", badgeClass: "readiness-mid", label: "Building Momentum" };
        }
        return { fillClass: "tier-low", badgeClass: "readiness-low", label: "Getting Started" };
    }

    function renderAnalysis(result) {
        currentAnalysis = result;
        const career = careerMap.get(result.target_role);
        const totalRequired = result.required_skills.length;
        const matchedCount = result.matched_skills.length;
        const missingCount = result.missing_skills.length;
        const additionalCount = result.additional_skills.length;
        const coverage = Number(result.coverage_percentage);
        const formattedCoverage = `${coverage}%`;

        // Update summary KPI cards.
        summaryRole.textContent = result.target_role;
        summaryCategory.textContent = career ? career.category : "Career Track";
        summaryCoverage.textContent = formattedCoverage;
        summaryFormula.textContent = `${matchedCount} of ${totalRequired} required`;
        summaryMatchedCount.textContent = String(matchedCount);
        summaryMissingCount.textContent = String(missingCount);

        // Update coverage overview panel.
        coverageRoleName.textContent = result.target_role;
        progressPercentText.textContent = formattedCoverage;
        coverageProgressBar.setAttribute("aria-valuenow", String(coverage));

        const tier = getCoverageTier(coverage);
        readinessBadge.textContent = tier.label;
        readinessBadge.className = `readiness-badge ${tier.badgeClass}`;
        coverageProgressFill.className = `progress-fill ${tier.fillClass}`;
        coverageProgressFill.style.width = `${Math.max(0, Math.min(100, coverage))}%`;

        formulaBreakdown.innerHTML = "";
        formulaBreakdown.appendChild(
            document.createTextNode(`Formula: (${matchedCount} ÷ ${totalRequired}) × 100 = `)
        );
        const strongPercent = document.createElement("strong");
        strongPercent.textContent = formattedCoverage;
        formulaBreakdown.appendChild(strongPercent);

        // Update existing skills summary with color-coding (matched vs additional).
        const matchedKeys = new Set(result.matched_skills.map(normalizeSkill));
        existingCountBadge.textContent = String(result.existing_skills.length);
        existingSkillsList.innerHTML = "";

        if (result.existing_skills.length === 0) {
            const empty = document.createElement("p");
            empty.className = "empty-state";
            empty.textContent = "No skills added yet. Enter your skills on the left to begin analysis.";
            existingSkillsList.appendChild(empty);
        } else {
            result.existing_skills.forEach((skill) => {
                const isMatched = matchedKeys.has(normalizeSkill(skill));
                const chip = document.createElement("span");
                chip.className = `skill-chip ${isMatched ? "chip-matched" : "chip-additional"}`;
                chip.textContent = skill;
                existingSkillsList.appendChild(chip);
            });
        }

        // Update required skills checklist.
        requiredCountBadge.textContent = String(totalRequired);
        requiredSkillsChecklist.innerHTML = "";
        result.required_skills.forEach((skill) => {
            const isMatched = matchedKeys.has(normalizeSkill(skill));
            const item = document.createElement("li");
            item.className = `checklist-item ${isMatched ? "is-matched" : "is-missing"}`;

            const dot = document.createElement("span");
            dot.className = "check-dot";
            dot.textContent = isMatched ? "✓" : "○";
            dot.setAttribute("aria-hidden", "true");

            const label = document.createElement("span");
            label.textContent = skill;

            item.appendChild(dot);
            item.appendChild(label);
            requiredSkillsChecklist.appendChild(item);
        });

        // Update the three separate result cards.
        matchedCountBadge.textContent = String(matchedCount);
        renderChipList(
            matchedSkillsList,
            result.matched_skills,
            "chip-matched",
            "No matched skills yet. Add skills above to see your strengths."
        );

        missingCountBadge.textContent = String(missingCount);
        renderChipList(
            missingSkillsList,
            result.missing_skills,
            "chip-missing",
            "Great job! You have 100% of the required skills for this role."
        );

        additionalCountBadge.textContent = String(additionalCount);
        renderChipList(
            additionalSkillsList,
            result.additional_skills,
            "chip-additional",
            "No extra skills outside this role's requirements."
        );

        // Keep links to Recommendations and Progress synced with active analysis.
        const recParams = new URLSearchParams({
            role: result.target_role || roleSelect.value,
            skills: (result.existing_skills || []).join(","),
        });
        if (activeStudentId) {
            recParams.set("student_id", activeStudentId);
        }
        const recHref = "/recommendations?" + recParams.toString();
        if (navRecommendationsLink) navRecommendationsLink.href = recHref;
        if (goToRecommendationsBtn) goToRecommendationsBtn.href = recHref;

        if (navProgressLink && activeStudentId) {
            navProgressLink.href =
                "/progress-reports?" + new URLSearchParams({ student_id: activeStudentId }).toString();
        }
    }

    function setLoading(isLoading) {
        analyzeBtn.disabled = isLoading;
        btnSpinner.hidden = !isLoading;
        analyzeBtnText.textContent = isLoading ? "Analyzing..." : "Analyze Skill Gap";
    }

    async function runAnalysis() {
        // Also capture any text left inside the input box before sending.
        if (skillInput.value.trim()) {
            addSkillsFromText(skillInput.value);
            skillInput.value = "";
        }

        const requestId = ++latestRequestId;
        setLoading(true);
        try {
            const response = await fetch(analyzeUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    target_role: roleSelect.value,
                    learner_skills: learnerSkills,
                }),
            });

            const data = await response.json();
            if (requestId !== latestRequestId) {
                return;
            }
            if (!response.ok) {
                showAlert(data.error || "Unable to analyze skills. Please check your input.", "error");
                return;
            }

            // Sync canonical formatting back to the tag list.
            learnerSkills = [...data.existing_skills];
            renderSkillTags();
            renderQuickAddChips();
            renderAnalysis(data);
        } catch (error) {
            if (requestId === latestRequestId) {
                showAlert("Could not reach the analysis server. Please ensure Flask is running.", "error");
            }
        } finally {
            if (requestId === latestRequestId) {
                setLoading(false);
            }
        }
    }

    // Sidebar mobile drawer helpers.
    function openSidebar() {
        sidebar.classList.add("open");
        sidebarOverlay.classList.add("open");
        mobileMenuBtn.setAttribute("aria-expanded", "true");
    }

    function closeSidebar() {
        sidebar.classList.remove("open");
        sidebarOverlay.classList.remove("open");
        mobileMenuBtn.setAttribute("aria-expanded", "false");
    }

    // Event bindings.
    mobileMenuBtn.addEventListener("click", () => {
        if (sidebar.classList.contains("open")) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    sidebarOverlay.addEventListener("click", closeSidebar);

    tagInputContainer.addEventListener("click", (event) => {
        if (event.target === tagInputContainer) {
            skillInput.focus();
        }
    });

    skillInput.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === ",") {
            event.preventDefault();
            if (skillInput.value.trim()) {
                addSkillsFromText(skillInput.value);
                skillInput.value = "";
            } else if (event.key === "Enter") {
                runAnalysis();
            }
        } else if (event.key === "Backspace" && !skillInput.value && learnerSkills.length > 0) {
            removeSkillByIndex(learnerSkills.length - 1);
            runAnalysis();
        }
    });

    skillInput.addEventListener("paste", (event) => {
        const pasted = (event.clipboardData || window.clipboardData).getData("text");
        if (pasted && pasted.includes(",")) {
            event.preventDefault();
            addSkillsFromText(pasted);
            skillInput.value = "";
        }
    });

    addTypedBtn.addEventListener("click", () => {
        if (!skillInput.value.trim()) {
            skillInput.focus();
            showAlert("Type a skill (or comma-separated list) first, then click Add Skill.", "info");
            return;
        }
        const summary = addSkillsFromText(skillInput.value);
        skillInput.value = "";
        if (summary.added > 0) {
            runAnalysis();
        }
    });

    roleSelect.addEventListener("change", () => {
        hideAlert();
        renderRoleDetails();
        runAnalysis();
    });

    careerShortcuts.forEach((button) => {
        button.addEventListener("click", () => {
            const targetCareer = button.dataset.career;
            if (roleSelect.value !== targetCareer) {
                roleSelect.value = targetCareer;
                hideAlert();
                renderRoleDetails();
                runAnalysis();
            }
            closeSidebar();
        });
    });

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        hideAlert();
        runAnalysis();
    });

    loadSampleBtn.addEventListener("click", () => {
        roleSelect.value = sampleProfile.target_role;
        learnerSkills = [...sampleProfile.learner_skills];
        skillInput.value = "";
        renderRoleDetails();
        renderSkillTags();
        showAlert("Loaded sample learner profile for demonstration.", "info");
        runAnalysis();
    });

    clearAllBtn.addEventListener("click", () => {
        learnerSkills = [];
        skillInput.value = "";
        renderSkillTags();
        renderQuickAddChips();
        showAlert("Cleared all skills. Showing 0% coverage baseline.", "info");
        runAnalysis();
    });

    // Initial render.
    renderRoleDetails();
    renderSkillTags();
    renderAnalysis(currentAnalysis);
})();
