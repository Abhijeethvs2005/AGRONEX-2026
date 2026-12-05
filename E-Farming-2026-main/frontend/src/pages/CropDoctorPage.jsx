import {
  AlertCircle,
  AlertTriangle,
  BookOpen,
  Camera,
  CheckCircle2,
  Eye,
  FileImage,
  HelpCircle,
  Info,
  Leaf,
  Loader2,
  Microscope,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Trash2,
  UploadCloud,
  X,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { SpeakButton } from "../components/SpeakButton";
import { StatusBadge } from "../components/StatusBadge";
import { useLanguage } from "../context/LanguageContext";
import {
  analyzeCropImage,
  deleteCropDoctorRecord,
  fetchCropDoctorModelInfo,
  listCropDoctorRecords,
} from "../services/cropDoctorService";
import { listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";

const CATEGORY_META = {
  healthy: { label: "Healthy Crop", tone: "success" },
  disease: { label: "Suspected Disease", tone: "warning" },
  pest_damage: { label: "Possible Pest Damage", tone: "warning" },
  nutrient_deficiency: { label: "Nutrient Deficiency", tone: "warning" },
  environmental_stress: { label: "Environmental Stress", tone: "neutral" },
  uncertain: { label: "Uncertain / Unclear", tone: "warning" },
  non_plant: { label: "No Plant Detected", tone: "error" },
};

const EVIDENCE_META = {
  high: { label: "High Visual Clarity", tone: "success" },
  moderate: { label: "Moderate Visual Evidence", tone: "neutral" },
  low: { label: "Low Visual Evidence", tone: "warning" },
  insufficient: { label: "Insufficient Evidence", tone: "error" },
};

export function CropDoctorPage() {
  const { language } = useLanguage();
  const fileInputRef = useRef(null);
  const [modelInfo, setModelInfo] = useState(null);
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [cropName, setCropName] = useState("Auto-detect");
  const [customCrop, setCustomCrop] = useState("");
  const [selectedFarmId, setSelectedFarmId] = useState("");
  const [selectedCropId, setSelectedCropId] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [uploadError, setUploadError] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [infoRes, recRes, farmsRes, cropsRes] = await Promise.all([
        fetchCropDoctorModelInfo(),
        listCropDoctorRecords(),
        listFarms(),
        listCrops(),
      ]);
      setModelInfo(infoRes);
      setRecords(recRes.items || []);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
    } catch (err) {
      setError(err?.message || "Failed to load AI Crop Doctor module.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const clearSelectedFile = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl("");
    setUploadError("");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  const handleRetryPhoto = () => {
    clearSelectedFile();
    setAnalysisResult(null);
    fileInputRef.current?.click();
  };

  const handleFileChange = (e) => {
    setUploadError("");
    const file = e.target.files?.[0];
    if (!file) {
      setSelectedFile(null);
      setPreviewUrl("");
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setUploadError("Only JPEG, PNG, or WEBP leaf images are allowed.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setUploadError("File exceeds 5 MB maximum upload limit.");
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setUploadError("");

    const finalCrop =
      cropName === "__custom__" ? customCrop.trim() : cropName.trim();
    if (finalCrop.length < 2) {
      setUploadError("Select a crop species or choose Auto-detect.");
      return;
    }
    if (!selectedFile) {
      setUploadError("Select a crop leaf image to upload.");
      return;
    }

    const formData = new FormData();
    formData.append("crop_name", finalCrop);
    if (selectedFarmId) formData.append("farm_id", selectedFarmId);
    if (selectedCropId) formData.append("crop_id", selectedCropId);
    formData.append("language", language || "en");
    formData.append("file", selectedFile);

    setAnalyzing(true);
    try {
      const res = await analyzeCropImage(formData);
      setAnalysisResult(res);
      await loadAll();
    } catch (err) {
      setUploadError(err?.message || "Image analysis request failed. Please try again.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDeleteRecord = async (recordId) => {
    if (!window.confirm("Delete this crop health scan record?")) return;
    try {
      await deleteCropDoctorRecord(recordId);
      await loadAll();
    } catch (err) {
      setError(err?.message || "Unable to delete record.");
    }
  };

  const effectiveCropName = cropName === "__custom__" ? customCrop : cropName;
  const isAutoDetect = effectiveCropName.trim().toLowerCase() === "auto-detect";
  const isVisionActive = Boolean(modelInfo?.vision_ai_configured || modelInfo?.model_trained);
  const isDatasetCovered =
    isAutoDetect ||
    modelInfo?.supported_dataset_crops?.some(
      (c) => c.toLowerCase() === effectiveCropName.trim().toLowerCase(),
    );

  const diag = analysisResult?.diagnosis;
  const qual = analysisResult?.quality_assessment;
  const catMeta = diag ? CATEGORY_META[diag.condition_category] || CATEGORY_META.uncertain : null;
  const evMeta = diag ? EVIDENCE_META[diag.evidence_strength] || EVIDENCE_META.low : null;
  const needsRetry = Boolean(
    diag?.is_uncertain ||
      qual?.retry_recommended ||
      (diag && diag.is_plant_visible === false),
  );

  const buildSpeakText = () => {
    if (!analysisResult) return "";
    if (!diag) {
      return `${analysisResult.crop_name}. ${analysisResult.limitations_note} ${analysisResult.educational_guidance}`;
    }
    const parts = [
      `Identified crop: ${diag.identified_crop}.`,
      `Screening result: ${diag.primary_condition}.`,
      diag.diagnostic_reasoning,
      diag.visible_symptoms?.length ? `Visible symptoms: ${diag.visible_symptoms.join(", ")}.` : "",
      diag.prevention_methods?.length ? `Prevention: ${diag.prevention_methods.join(". ")}.` : "",
      diag.management_recommendations?.length
        ? `Management: ${diag.management_recommendations.join(". ")}.`
        : "",
    ];
    return parts.filter(Boolean).join(" ");
  };

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-24 rounded-2xl bg-surface-muted" />
        <div className="h-72 rounded-2xl bg-surface-muted" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Honest Engine Status & Disclaimer Banner */}
      {modelInfo && (
        <section className="space-y-3">
          <div
            className={`flex flex-col justify-between gap-3 rounded-2xl border px-4 py-3 text-xs sm:flex-row sm:items-center ${
              isVisionActive
                ? "border-agri-200 bg-agri-50 text-forest-950"
                : "border-amber-300 bg-amber-50 text-amber-950"
            }`}
          >
            <div className="flex items-start gap-2.5 sm:items-center">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-agri-700 sm:mt-0" />
              <div>
                <span className="font-bold">
                  Analysis Engine:{" "}
                  {modelInfo.model_trained
                    ? "Trained Classification Model"
                    : modelInfo.vision_ai_configured
                      ? `Gemini Vision (${modelInfo.model_version || "Multimodal"})`
                      : "Not Configured"}
                </span>{" "}
                &mdash; <span>{modelInfo.status_message}</span>
              </div>
            </div>
            <StatusBadge
              label={
                modelInfo.model_trained
                  ? "Model Ready"
                  : modelInfo.vision_ai_configured
                    ? "Vision AI Active"
                    : "Screening Disabled"
              }
              tone={isVisionActive ? "success" : "warning"}
            />
          </div>

          <div className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50/70 px-4 py-3 text-xs text-rose-900">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{modelInfo.diagnosis_disclaimer}</span>
          </div>
        </section>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Upload & Result Grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="rounded-2xl border border-border-subtle bg-white p-5 sm:p-6 shadow-[var(--shadow-card)] lg:col-span-5">
          <div className="mb-4 flex items-center gap-2 border-b border-border-subtle pb-3">
            <Microscope className="h-4 w-4 text-agri-700" />
            <h2 className="font-display text-base font-bold text-forest-950">
              Upload Crop / Leaf Photo
            </h2>
          </div>

          {/* Photography Guidance */}
          <div className="mb-4 rounded-xl border border-agri-200 bg-agri-50/60 p-3 text-[11px] text-forest-900">
            <p className="flex items-center gap-1.5 font-bold text-forest-950">
              <Camera className="h-3.5 w-3.5 text-agri-700" />
              Photo Tips for Accurate Screening
            </p>
            <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-slate-700">
              <li>Take a sharp close-up (15&ndash;25 cm away) of one or two affected leaves.</li>
              <li>Use bright, indirect daylight; avoid deep shadows, glare, or motion blur.</li>
              <li>Include the border between healthy green tissue and spots/discoloration.</li>
            </ul>
          </div>

          {uploadError && (
            <div className="mb-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <span>{uploadError}</span>
            </div>
          )}

          <form onSubmit={handleAnalyze} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Crop Species *
                </label>
                <select
                  value={cropName}
                  onChange={(e) => setCropName(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-xs font-medium"
                >
                  <option value="Auto-detect">Auto-detect from image</option>
                  <optgroup label="Karnataka Priority Crops">
                    {(modelInfo?.unsupported_karnataka_crops || []).map((c) => (
                      <option key={c} value={c}>
                        {c}
                        {!isVisionActive ? " (Dataset Gap)" : ""}
                      </option>
                    ))}
                  </optgroup>
                  <optgroup label="PlantVillage / PlantDoc Covered">
                    {(modelInfo?.supported_dataset_crops || []).map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </optgroup>
                  <option value="__custom__">Other Crop</option>
                </select>
              </div>

              {cropName === "__custom__" ? (
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Custom Crop Name *
                  </label>
                  <input
                    type="text"
                    value={customCrop}
                    onChange={(e) => setCustomCrop(e.target.value)}
                    placeholder="e.g., Mango, Chili, Cotton"
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-xs"
                  />
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Link Farm (Optional)
                  </label>
                  <select
                    value={selectedFarmId}
                    onChange={(e) => setSelectedFarmId(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-xs"
                  >
                    <option value="">None</option>
                    {farms.map((f) => (
                      <option key={f.id} value={f.id}>
                        {f.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {crops.length > 0 && (
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Link Registered Crop Cycle (Optional)
                </label>
                <select
                  value={selectedCropId}
                  onChange={(e) => setSelectedCropId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-xs"
                >
                  <option value="">None</option>
                  {crops.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.crop_name} ({c.farm_name || "Farm"})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {effectiveCropName.trim() && !isDatasetCovered && !modelInfo?.vision_ai_configured && (
              <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <span>
                  <strong>Dataset Limitation:</strong> {effectiveCropName} is not covered by PlantVillage or PlantDoc.
                </span>
              </div>
            )}

            <div className="relative">
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-border-subtle bg-surface-canvas p-5 text-center transition hover:border-agri-500">
                {previewUrl ? (
                  <div className="w-full space-y-2">
                    <img
                      src={previewUrl}
                      alt="Selected crop leaf preview"
                      className="mx-auto max-h-56 rounded-xl object-contain"
                    />
                    <p className="text-[11px] font-medium text-slate-600">
                      {selectedFile?.name} &bull;{" "}
                      {selectedFile ? `${(selectedFile.size / 1024).toFixed(1)} KB` : ""} &bull; Click to replace
                    </p>
                  </div>
                ) : (
                  <>
                    <UploadCloud className="h-8 w-8 text-agri-600" />
                    <span className="mt-2 text-xs font-semibold text-forest-950">
                      Click to upload a crop or leaf photo (JPEG, PNG, WEBP &bull; max 5 MB)
                    </span>
                    <span className="mt-1 text-[11px] text-slate-500">
                      Checked for clarity &amp; lighting before visual symptom analysis
                    </span>
                  </>
                )}
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={handleFileChange}
                  className="sr-only"
                />
              </label>
              {previewUrl && (
                <button
                  type="button"
                  onClick={clearSelectedFile}
                  title="Remove selected image"
                  className="absolute right-2.5 top-2.5 rounded-full bg-white/90 p-1 text-slate-600 shadow hover:bg-rose-50 hover:text-rose-700"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            <button
              type="submit"
              disabled={analyzing || !selectedFile}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-forest-800 disabled:opacity-50"
            >
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Inspecting Image Quality &amp; Leaf Symptoms...</span>
                </>
              ) : (
                <>
                  <FileImage className="h-4 w-4" />
                  <span>Analyze Crop Health</span>
                </>
              )}
            </button>
          </form>
        </section>

        {/* Analysis Outcome */}
        <section className="rounded-2xl border border-border-subtle bg-white p-5 sm:p-6 shadow-[var(--shadow-card)] lg:col-span-7">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <h2 className="font-display text-base font-bold text-forest-950">
              Visual Screening &amp; Guidance
            </h2>
            {analysisResult?.analysis_engine && (
              <StatusBadge
                label={
                  diag?.is_ai_generated_screening
                    ? `AI Screening • ${analysisResult.analysis_engine}`
                    : analysisResult.analysis_engine
                }
                tone="neutral"
              />
            )}
          </div>

          {analyzing ? (
            <div className="flex flex-col items-center justify-center space-y-3 py-14 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-agri-700" />
              <p className="text-sm font-semibold text-forest-950">
                Examining leaf surfaces, spots, and crop traits...
              </p>
              <p className="max-w-sm text-xs text-slate-500">
                Checking focus and lighting, identifying the crop visually, and inspecting visible symptoms without guessing.
              </p>
            </div>
          ) : !analysisResult ? (
            <div className="py-14 text-center text-xs text-slate-500">
              Upload a clear leaf photo on the left to identify the crop, inspect visible symptoms, distinguish diseases from pests or nutrient deficiencies, and get safe management steps.
            </div>
          ) : (
            <div className="space-y-4 text-xs">
              {/* Uncertainty / Retry Banner */}
              {needsRetry && (
                <div className="rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-amber-950">
                  <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                    <div className="flex items-start gap-2">
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                      <div>
                        <p className="font-bold">
                          {diag?.is_plant_visible === false
                            ? "Plant / Leaf Not Clearly Visible"
                            : "Diagnosis Uncertain — Better Photo Recommended"}
                        </p>
                        {qual?.issues?.length > 0 && (
                          <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[11px]">
                            {qual.issues.map((iss, i) => (
                              <li key={i}>{iss}</li>
                            ))}
                          </ul>
                        )}
                        {diag?.additional_info_needed?.length > 0 && (
                          <ul className="mt-1.5 list-disc space-y-0.5 pl-4 text-[11px]">
                            {diag.additional_info_needed.map((step, i) => (
                              <li key={i}>{step}</li>
                            ))}
                          </ul>
                        )}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={handleRetryPhoto}
                      className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-amber-900 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-amber-800"
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Retry Photo
                    </button>
                  </div>
                </div>
              )}

              {/* Primary Crop + Condition Header */}
              {diag ? (
                <div className="rounded-2xl border border-border-subtle bg-surface-canvas p-4 space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                        <Leaf className="h-3.5 w-3.5 text-agri-700" />
                        Identified Crop: {diag.identified_crop}
                      </p>
                      <h3 className="mt-1 font-display text-base font-bold text-forest-950">
                        {diag.primary_condition}
                      </h3>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {catMeta && <StatusBadge label={catMeta.label} tone={catMeta.tone} />}
                      {evMeta && <StatusBadge label={evMeta.label} tone={evMeta.tone} />}
                    </div>
                  </div>

                  {diag.crop_matches_selection === false && (
                    <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-900">
                      <HelpCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                      <span>
                        Visual crop looks like <strong>{diag.identified_crop}</strong> rather than the selected{" "}
                        <strong>{analysisResult.crop_name}</strong>. Advice below is tailored to the visually identified crop.
                      </span>
                    </div>
                  )}

                  {diag.diagnostic_reasoning && (
                    <div className="rounded-xl bg-white p-3 border border-border-subtle">
                      <p className="flex items-center gap-1.5 font-bold text-forest-950">
                        <Sparkles className="h-3.5 w-3.5 text-agri-700" />
                        Why This Condition Was Identified
                      </p>
                      <p className="mt-1 leading-relaxed text-slate-700">
                        {diag.diagnostic_reasoning}
                      </p>
                    </div>
                  )}
                </div>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-display text-sm font-bold text-forest-950">
                    {analysisResult.crop_name}
                  </span>
                  <StatusBadge
                    label={analysisResult.status.replace(/_/g, " ")}
                    tone={analysisResult.status === "analyzed" ? "success" : "warning"}
                  />
                </div>
              )}

              {/* Legacy / Calibrated Classifier Candidates (only when calibrated confidence exists) */}
              {!diag && analysisResult.predictions?.length > 0 && (
                <div className="space-y-2 rounded-xl border border-agri-200 bg-agri-50 p-3.5">
                  <p className="font-bold text-forest-950">
                    Candidate Disease Categories (Screening Aid Only)
                  </p>
                  {analysisResult.predictions.map((pred) => (
                    <div key={pred.condition} className="flex items-center justify-between">
                      <span className="font-medium text-forest-950">{pred.condition}</span>
                      {pred.confidence != null && (
                        <StatusBadge
                          label={`${(pred.confidence * 100).toFixed(1)}% model score`}
                          tone="neutral"
                        />
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* Visible Symptoms & Possible Causes */}
              {diag && (diag.visible_symptoms?.length > 0 || diag.possible_causes?.length > 0) && (
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5">
                    <p className="flex items-center gap-1.5 font-bold text-forest-950">
                      <Eye className="h-3.5 w-3.5 text-agri-700" />
                      Visible Symptoms Detected
                    </p>
                    {diag.visible_symptoms?.length > 0 ? (
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-700">
                        {diag.visible_symptoms.map((sym, idx) => (
                          <li key={idx}>{sym}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-1.5 text-slate-500">No distinct foliar lesions observed.</p>
                    )}
                  </div>

                  <div className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5">
                    <p className="flex items-center gap-1.5 font-bold text-forest-950">
                      <Stethoscope className="h-3.5 w-3.5 text-agri-700" />
                      Possible Causes &amp; Alternatives
                    </p>
                    {diag.possible_causes?.length > 0 ? (
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-700">
                        {diag.possible_causes.map((cause, idx) => (
                          <li key={idx}>{cause}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-1.5 text-slate-500">No causal pathogen or stress established.</p>
                    )}
                    {diag.alternative_possibilities?.length > 0 && (
                      <p className="mt-2 border-t border-border-subtle pt-1.5 text-[11px] text-slate-600">
                        <strong>Differential checks:</strong> {diag.alternative_possibilities.join("; ")}
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* Prevention & Treatment / Management */}
              {diag ? (
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-agri-200 bg-agri-50/50 p-3.5">
                    <p className="flex items-center gap-1.5 font-bold text-forest-950">
                      <ShieldCheck className="h-3.5 w-3.5 text-agri-700" />
                      Practical Prevention Methods
                    </p>
                    {diag.prevention_methods?.length > 0 ? (
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-700">
                        {diag.prevention_methods.map((item, idx) => (
                          <li key={idx}>{item}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-1.5 text-slate-500">Follow standard clean-field hygiene and crop rotation.</p>
                    )}
                  </div>

                  <div className="rounded-xl border border-forest-200 bg-surface-canvas p-3.5">
                    <p className="flex items-center gap-1.5 font-bold text-forest-950">
                      <CheckCircle2 className="h-3.5 w-3.5 text-forest-700" />
                      Management &amp; Next Steps
                    </p>
                    {diag.management_recommendations?.length > 0 ? (
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-700">
                        {diag.management_recommendations.map((item, idx) => (
                          <li key={idx}>{item}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-1.5 text-slate-500">{analysisResult.educational_guidance}</p>
                    )}
                    {diag.expert_consultation_note && (
                      <p className="mt-2 border-t border-border-subtle pt-1.5 text-[11px] text-forest-900">
                        {diag.expert_consultation_note}
                      </p>
                    )}
                  </div>
                </div>
              ) : (
                <div className="rounded-xl border border-border-subtle bg-surface-canvas p-3">
                  <p className="font-bold text-forest-950">
                    Educational Scouting &amp; Expert Guidance
                  </p>
                  <p className="mt-1 leading-relaxed text-slate-700">
                    {analysisResult.educational_guidance}
                  </p>
                </div>
              )}

              {/* Image Verification & Limitations */}
              <div className="rounded-xl bg-surface-canvas p-3 text-[11px] text-slate-600">
                <p className="font-semibold text-forest-950">
                  Image Check: {analysisResult.image_summary.format} ({analysisResult.image_summary.original_width}
                  &times;{analysisResult.image_summary.original_height}px &bull;{" "}
                  {(analysisResult.image_summary.file_size_bytes / 1024).toFixed(1)} KB)
                  {qual && ` • Quality: ${qual.quality_status.toUpperCase()}`}
                </p>
                <p className="mt-1 leading-relaxed text-amber-950">
                  <strong>Important Notice:</strong> {analysisResult.limitations_note}
                </p>
              </div>

              <div className="pt-1">
                <SpeakButton language={language} text={buildSpeakText()} />
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Dataset Licenses, Attribution & Scan History */}
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
          <div className="mb-3 flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-agri-700" />
            <h3 className="font-display text-sm font-bold text-forest-950">
              Dataset Licenses, Attribution &amp; Limitations
            </h3>
          </div>

          <div className="space-y-3">
            {(modelInfo?.datasets || []).map((ds) => (
              <div
                key={ds.name}
                className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5 text-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-forest-950">{ds.name}</span>
                  <StatusBadge label={ds.license} tone="neutral" />
                </div>
                <p className="mt-1 text-[11px] font-medium text-slate-600">
                  Attribution: {ds.attribution}
                </p>
                <p className="mt-1 text-[11px] text-slate-600">
                  Coverage: {ds.coverage}
                </p>
                <p className="mt-1 text-[11px] text-amber-900">
                  Limitations: {ds.limitations}
                </p>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
          <h3 className="mb-3 font-display text-sm font-bold text-forest-950">
            Recent Leaf Scan History ({records.length})
          </h3>
          {records.length === 0 ? (
            <p className="text-xs text-slate-500">No leaf scans uploaded yet.</p>
          ) : (
            <div className="max-h-[340px] space-y-2.5 overflow-y-auto">
              {records.map((rec) => (
                <div
                  key={rec.id}
                  className="flex items-start justify-between gap-3 rounded-xl border border-border-subtle bg-surface-canvas p-3 text-xs"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-forest-950">
                        {rec.crop_name}
                      </span>
                      <StatusBadge
                        label={
                          rec.diagnosis?.is_uncertain
                            ? "uncertain"
                            : rec.status.replace(/_/g, " ")
                        }
                        tone={
                          rec.status === "analyzed" && !rec.diagnosis?.is_uncertain
                            ? "success"
                            : "warning"
                        }
                      />
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {rec.original_filename || "leaf.jpg"} &bull;{" "}
                      {new Date(rec.created_at).toLocaleString("en-IN")}
                    </p>
                    {rec.predicted_condition && (
                      <p className="mt-1 text-[11px] font-medium text-forest-900">
                        Screening: {rec.predicted_condition}
                      </p>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteRecord(rec.id)}
                    className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
