/**
 * Shared frontend helpers for the SkillBridge Learner Profile module.
 * All backend communication goes through the existing Flask REST API using fetch().
 */

(function (window) {
  "use strict";

  async function apiRequest(url, options) {
    const config = Object.assign({ headers: {} }, options);
    if (config.body !== undefined && typeof config.body !== "string") {
      config.headers["Content-Type"] = "application/json";
      config.body = JSON.stringify(config.body);
    }

    let response;
    try {
      response = await fetch(url, config);
    } catch (_networkErr) {
      const err = new Error("Unable to reach the server. Make sure Flask is running.");
      err.status = 0;
      throw err;
    }

    let payload = null;
    try {
      payload = await response.json();
    } catch (_parseErr) {
      payload = null;
    }

    if (!response.ok || (payload && payload.success === false)) {
      const err = new Error(
        (payload && payload.error) || `Request failed with status ${response.status}.`
      );
      err.status = response.status;
      err.fieldErrors = (payload && payload.errors) || {};
      throw err;
    }

    return payload;
  }

  function showToast(message, type) {
    const region = document.getElementById("toast-region");
    if (!region) return;

    const toast = document.createElement("div");
    toast.className = `toast ${type === "error" ? "toast-error" : "toast-success"}`;
    toast.setAttribute("role", "status");
    toast.textContent = message;
    region.appendChild(toast);

    window.setTimeout(() => {
      toast.remove();
    }, 4200);
  }

  function populateSelect(selectEl, options, placeholderText, selectedValue) {
    if (!selectEl) return;
    selectEl.textContent = "";

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = placeholderText;
    selectEl.appendChild(placeholder);

    (options || []).forEach((value) => {
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = value;
      if (selectedValue && selectedValue === value) {
        opt.selected = true;
      }
      selectEl.appendChild(opt);
    });
  }

  function getInitials(fullName) {
    if (!fullName || typeof fullName !== "string") return "--";
    const parts = fullName.trim().split(/\s+/).filter(Boolean);
    if (parts.length === 0) return "--";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function formatDateTime(isoString) {
    if (!isoString) return "—";
    const parsed = new Date(isoString);
    if (Number.isNaN(parsed.getTime())) return isoString;
    return parsed.toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  }

  function formatCourseMonth(dateStr) {
    if (!dateStr) return "";
    // Handles YYYY-MM and YYYY-MM-DD cleanly without timezone shifting
    const monthMatch = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(dateStr);
    if (!monthMatch) return dateStr;
    const year = Number(monthMatch[1]);
    const monthIndex = Number(monthMatch[2]) - 1;
    const day = monthMatch[3] ? Number(monthMatch[3]) : null;
    const months = [
      "Jan", "Feb", "Mar", "Apr", "May", "Jun",
      "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ];
    const monthName = months[monthIndex] || monthMatch[2];
    return day ? `${day} ${monthName} ${year}` : `${monthName} ${year}`;
  }

  function clearFormErrors(formEl, alertEl) {
    if (alertEl) {
      alertEl.textContent = "";
      alertEl.classList.add("hidden");
    }
    if (!formEl) return;

    formEl.querySelectorAll(".field-error").forEach((el) => {
      el.textContent = "";
      el.classList.add("hidden");
    });
    formEl.querySelectorAll(".input-invalid").forEach((el) => {
      el.classList.remove("input-invalid");
    });
  }

  function showFormErrors(formEl, alertEl, generalMessage, fieldErrors) {
    let shownFieldError = false;
    if (formEl && fieldErrors) {
      Object.entries(fieldErrors).forEach(([fieldName, message]) => {
        const errorEl = formEl.querySelector(`[data-error-for="${fieldName}"]`);
        const inputEl = formEl.querySelector(`[name="${fieldName}"]`);
        if (errorEl) {
          errorEl.textContent = message;
          errorEl.classList.remove("hidden");
          shownFieldError = true;
        }
        if (inputEl) {
          inputEl.classList.add("input-invalid");
        }
      });
    }

    if (alertEl && (!shownFieldError || !fieldErrors || Object.keys(fieldErrors).length === 0)) {
      alertEl.textContent = generalMessage || "Please check the highlighted fields.";
      alertEl.classList.remove("hidden");
    }
  }

  function setButtonLoading(buttonEl, isLoading, loadingText, defaultText) {
    if (!buttonEl) return;
    buttonEl.disabled = isLoading;
    buttonEl.textContent = isLoading ? loadingText : defaultText;
  }

  window.SkillBridge = {
    apiRequest,
    showToast,
    populateSelect,
    getInitials,
    formatDateTime,
    formatCourseMonth,
    clearFormErrors,
    showFormErrors,
    setButtonLoading,
  };
})(window);
