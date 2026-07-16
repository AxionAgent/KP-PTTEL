import { useState } from "react";
import { CircleCheck, Info, ShieldAlert, X } from "lucide-react";
import { apiClient } from "../services/apiClient";
import { useAuth } from "../context/AuthContext";
import "../styles/requestAdmin.css";

/**
 * RequestAdminModal
 * ------------------------------------------------------------------
 * Popup triggered from the "Request Admin Access" icon next to the
 * Export button on the Dashboard. Mirrors the Admin Portal mockup:
 *   1) User Information + "Do you need administrator access?" panel
 *   2) After submitting -> "Request Submitted!" confirmation screen
 * The actual approve/decline happens later from an Admin/Superuser in
 * the Admin Portal (see Admin.jsx "Admin Access Requests" section).
 */
export default function RequestAdminModal({ open, onClose }) {
  const { user, updateProfile } = useAuth();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [justSubmitted, setJustSubmitted] = useState(false);

  if (!open || !user) return null;

  const status = user.adminRequestStatus || null;
  const isAlreadyAdmin = user.role === "admin" || user.role === "superuser";

  async function handleRequestAdmin() {
    setIsSubmitting(true);
    setError("");
    try {
      const res = await apiClient.post("/users/request-admin");
      updateProfile({ adminRequestStatus: res.adminRequestStatus || "pending" });
      setJustSubmitted(true);
    } catch (err) {
      setError(err.message || "Failed to submit request.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleClose() {
    setJustSubmitted(false);
    setError("");
    onClose();
  }

  const showConfirmation = justSubmitted || status === "pending";

  return (
    <div className="dash-modal-overlay" onClick={handleClose}>
      <div
        className="dash-modal-box reqadmin-box"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="reqadmin-title"
      >
        <div className="dash-modal-header">
          <h2 id="reqadmin-title" className="dash-modal-title reqadmin-title">
            <Info size={22} className="reqadmin-title-icon" />
            User Information
          </h2>
          <button className="dash-modal-close" onClick={handleClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>

        <div className="dash-modal-body reqadmin-body">
          <div className="reqadmin-info-grid">
            <div className="reqadmin-info-item">
              <span className="reqadmin-info-label">Full Name</span>
              <span className="reqadmin-info-value">{user.name}</span>
            </div>
            <div className="reqadmin-info-item">
              <span className="reqadmin-info-label">Employee ID</span>
              <span className="reqadmin-info-value">{user.employeeId || "-"}</span>
            </div>
            <div className="reqadmin-info-item">
              <span className="reqadmin-info-label">Department</span>
              <span className="reqadmin-info-value">{user.department || "-"}</span>
            </div>
            <div className="reqadmin-info-item">
              <span className="reqadmin-info-label">Email Address</span>
              <span className="reqadmin-info-value">{user.email}</span>
            </div>
            <div className="reqadmin-info-item">
              <span className="reqadmin-info-label">Account Role</span>
              <span className={`reqadmin-role-badge reqadmin-role-badge--${user.role}`}>
                {user.role.toUpperCase()}
              </span>
            </div>
          </div>

          <hr className="reqadmin-divider" />

          {isAlreadyAdmin ? (
            <div className="reqadmin-status-panel">
              <CircleCheck size={20} color="#2E7D32" />
              <p>You already have administrator access on this account.</p>
            </div>
          ) : status === "declined" && !justSubmitted ? (
            <>
              <div className="reqadmin-status-panel reqadmin-status-panel--declined">
                <ShieldAlert size={20} color="#C62828" />
                <p>Your previous request was declined by the Super Admin. You may submit a new request.</p>
              </div>
              <h3 className="reqadmin-question">Do you need administrator access?</h3>
              <p className="reqadmin-hint">
                Please ensure that you strictly require this privilege and will utilize it
                responsibly and appropriately.
              </p>
              {error && <p className="reqadmin-error">{error}</p>}
              <button
                type="button"
                className="reqadmin-btn-request"
                onClick={handleRequestAdmin}
                disabled={isSubmitting}
              >
                {isSubmitting ? "Sending..." : "Request Admin Access"}
              </button>
            </>
          ) : !showConfirmation ? (
            <>
              <h3 className="reqadmin-question">Do you need administrator access?</h3>
              <p className="reqadmin-hint">
                Please ensure that you strictly require this privilege and will utilize it
                responsibly and appropriately.
              </p>
              {error && <p className="reqadmin-error">{error}</p>}
              <button
                type="button"
                className="reqadmin-btn-request"
                onClick={handleRequestAdmin}
                disabled={isSubmitting}
              >
                {isSubmitting ? "Sending..." : "Request Admin Access"}
              </button>
            </>
          ) : (
            <div className="reqadmin-submitted">
              <div className="reqadmin-submitted-icon">
                <CircleCheck size={40} color="#fff" />
              </div>
              <h3 className="reqadmin-submitted-title">Request Submitted!</h3>
              <p className="reqadmin-submitted-text">
                Your application for administrator access has been successfully sent to the
                Super Admin. Your account role will update automatically once reviewed.
              </p>
              <button type="button" className="reqadmin-btn-gotit" onClick={handleClose}>
                Got It
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
