import React, { useState, useEffect } from 'react';
import api from '../../api/client';
import { downloadCertificatePdf } from '../../utils/certificatePdf';
import { Award, Download, Clock, CheckCircle2, AlertCircle, Calendar } from 'lucide-react';

const InternCertificate = () => {
  const [certificates, setCertificates] = useState([]);
  const [profileData, setProfileData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [certRes, profileRes] = await Promise.all([
        api.get('/intern/certificate/'),
        api.get('/intern/profile/'),
      ]);
      setCertificates(Array.isArray(certRes.data) ? certRes.data : []);
      setProfileData(profileRes.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const periods = profileData?.periods || profileData?.user?.internship_periods || [];
  const completedProjects = profileData?.summary?.completed || 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-xs">
        <h1 className="text-xl font-bold text-gray-900">Internship Completion Certificates</h1>
        <p className="text-sm text-gray-600 mt-1">
          Certificate requests are automatically created once your Mentor marks an internship (or each 1-month BEAT period) completed.
          Verified PDF certificates become downloadable here immediately after HR approval.
        </p>
      </div>

      {/* Period Progression Overview (supports 4 separate 1-month periods for BEAT Data Analytics) */}
      {periods.length > 0 && (
        <div className="bg-white p-6 rounded-2xl border border-gray-100 shadow-xs">
          <h2 className="text-base font-bold text-gray-900 mb-3">
            Internship Periods & Certification Status ({periods.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {periods.map((prd) => (
              <div
                key={prd.id || prd.period_number}
                className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 flex items-center justify-between gap-3"
              >
                <div>
                  <div className="font-bold text-gray-900 text-sm">
                    {prd.period_title || `Internship ${prd.period_number}`} ({prd.duration})
                  </div>
                  <div className="text-xs text-gray-600 flex items-center gap-1 mt-0.5">
                    <Calendar className="w-3.5 h-3.5 text-gray-400" />
                    <span>{prd.start_date} → {prd.end_date}</span>
                  </div>
                </div>
                <span
                  className={`px-2.5 py-1 rounded-full text-xs font-semibold shrink-0 ${
                    prd.status === 'Certificate Approved' || prd.status === 'Completed'
                      ? 'bg-emerald-100 text-emerald-800'
                      : prd.status === 'Certificate Pending'
                      ? 'bg-amber-100 text-amber-800'
                      : prd.status === 'Certificate Rejected'
                      ? 'bg-rose-100 text-rose-800'
                      : prd.status === 'Ongoing'
                      ? 'bg-blue-100 text-blue-800'
                      : 'bg-slate-200 text-slate-700'
                  }`}
                >
                  {prd.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Certificates List */}
      {loading ? (
        <div className="p-12 text-center text-gray-500">Loading certificate records...</div>
      ) : certificates.length === 0 ? (
        <div className="bg-white rounded-3xl border border-gray-100 shadow-xs p-8 max-w-2xl mx-auto space-y-5">
          <div className="flex items-center space-x-4">
            <div className="w-14 h-14 rounded-2xl bg-blue-50 text-blue-600 flex items-center justify-center shrink-0">
              <Award className="w-7 h-7" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-gray-900">Awaiting Mentor Completion Sign-Off</h2>
              <p className="text-sm text-gray-600">
                No certificate requests have been generated yet. Once your assigned Mentor completes your internship
                (or a 1-month period), a certificate request is automatically routed to HR for approval.
              </p>
            </div>
          </div>

          <div className="p-4 bg-slate-50 rounded-2xl border border-slate-100 space-y-2 text-sm">
            <div className="flex items-center justify-between text-gray-700">
              <span>Completed Projects</span>
              <span className="font-bold text-gray-900">{completedProjects}</span>
            </div>
            <div className="flex items-center justify-between text-gray-700">
              <span>Assigned Mentor</span>
              <span className="font-bold text-gray-900">{profileData?.user?.assigned_mentor_name || 'Unassigned'}</span>
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {certificates.map((cert) => (
            <div
              key={cert.id}
              className={`bg-white rounded-2xl border shadow-xs p-6 flex flex-col justify-between space-y-4 ${
                cert.status === 'APPROVED'
                  ? 'border-emerald-200'
                  : cert.status === 'REJECTED'
                  ? 'border-rose-200'
                  : 'border-amber-200'
              }`}
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-gray-500">
                      {cert.period_title || 'Full Internship Certificate'}
                    </div>
                    <h3 className="text-lg font-bold text-gray-900 mt-0.5">
                      {cert.intern_name}
                    </h3>
                  </div>
                  {cert.status === 'APPROVED' ? (
                    <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800">
                      <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                      Approved
                    </span>
                  ) : cert.status === 'REJECTED' ? (
                    <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-rose-100 text-rose-800">
                      <AlertCircle className="w-3.5 h-3.5 mr-1" />
                      Rejected
                    </span>
                  ) : (
                    <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800">
                      <Clock className="w-3.5 h-3.5 mr-1" />
                      Pending HR Approval
                    </span>
                  )}
                </div>

                <div className="text-xs text-gray-600 space-y-1 bg-slate-50 p-3 rounded-xl border border-slate-100">
                  <div>
                    <strong>Period Dates:</strong>{' '}
                    {cert.start_date && cert.end_date ? `${cert.start_date} → ${cert.end_date}` : 'N/A'}
                  </div>
                  {cert.completion_date && (
                    <div>
                      <strong>Completion Date:</strong> {cert.completion_date}
                    </div>
                  )}
                  {cert.completed_by_mentor_name && (
                    <div>
                      <strong>Completed By Mentor:</strong> {cert.completed_by_mentor_name}
                    </div>
                  )}
                  {cert.certificate_number && (
                    <div className="font-mono">
                      <strong>Certificate ID:</strong> {cert.certificate_number}
                    </div>
                  )}
                </div>

                {cert.status === 'REJECTED' && cert.rejection_reason && (
                  <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800">
                    <strong>HR Feedback:</strong> {cert.rejection_reason}
                  </div>
                )}
              </div>

              {cert.status === 'APPROVED' && (
                <button
                  type="button"
                  onClick={() => downloadCertificatePdf(cert)}
                  className="w-full inline-flex items-center justify-center space-x-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition-colors cursor-pointer"
                >
                  <Download className="w-4 h-4" />
                  <span>Download Verified PDF</span>
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default InternCertificate;
