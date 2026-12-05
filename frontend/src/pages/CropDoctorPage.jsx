import {
  AlertCircle,
  AlertTriangle,
  BookOpen,
  FileImage,
  Info,
  Loader2,
  Microscope,
  ShieldAlert,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "../components/StatusBadge";
import {
  analyzeCropImage,
  deleteCropDoctorRecord,
  fetchCropDoctorModelInfo,
  listCropDoctorRecords,
} from "../services/cropDoctorService";
import { listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";

export function CropDoctorPage() {
  const [modelInfo, setModelInfo] = useState(null);
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [cropName, setCropName] = useState("Tomato");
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
      setUploadError("Enter a valid crop name.");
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
    formData.append("file", selectedFile);

    setAnalyzing(true);
    try {
      const res = await analyzeCropImage(formData);
      setAnalysisResult(res);
      await loadAll();
    } catch (err) {
      setUploadError(err?.message || "Image analysis request failed.");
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
  const isDatasetCovered = modelInfo?.supported_dataset_crops?.some(
    (c) => c.toLowerCase() === effectiveCropName.trim().toLowerCase(),
  );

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
      {/* Honest Model Status & Disclaimer Banner */}
      {modelInfo && (
        <section className="space-y-3">
          <div
            className={`flex flex-col justify-between gap-3 rounded-2xl border px-4 py-3 text-xs sm:flex-row sm:items-center ${
              modelInfo.model_trained
                ? "border-agri-200 bg-agri-50 text-forest-950"
                : "border-amber-300 bg-amber-50 text-amber-950"
            }`}
          >
            <div className="flex items-start gap-2.5 sm:items-center">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 sm:mt-0" />
              <div>
                <span className="font-bold">
                  Model Status:{" "}
                  {modelInfo.model_trained ? "Trained & Evaluated" : "Not Trained Yet"}
                </span>{" "}
                &mdash; <span>{modelInfo.status_message}</span>
              </div>
            </div>
            <StatusBadge
              label={modelInfo.model_trained ? "Model Ready" : "Screening Disabled"}
              tone={modelInfo.model_trained ? "success" : "warning"}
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
        <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] lg:col-span-6">
          <div className="mb-4 flex items-center gap-2 border-b border-border-subtle pb-3">
            <Microscope className="h-4 w-4 text-agri-700" />
            <h2 className="font-display text-base font-bold text-forest-950">
              Upload Crop Leaf Image
            </h2>
          </div>

          {uploadError && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
              {uploadError}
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
                  <optgroup label="Covered by PlantVillage / PlantDoc">
                    {(modelInfo?.supported_dataset_crops || []).map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </optgroup>
                  <optgroup label="Karnataka Priority Crops (Dataset Gap)">
                    {(modelInfo?.unsupported_karnataka_crops || []).map((c) => (
                      <option key={c} value={c}>
                        {c} (Unsupported by PlantVillage/PlantDoc)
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
                    placeholder="Enter crop name"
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

            {effectiveCropName.trim() && !isDatasetCovered && (
              <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <span>
                  <strong>Dataset Limitation:</strong> {effectiveCropName} is
                  not covered by PlantVillage or PlantDoc. Uploading will record
                  your scan and provide KVK scouting guidance without guessing
                  an unverified disease label.
                </span>
              </div>
            )}

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-border-subtle bg-surface-canvas p-6 text-center transition hover:border-agri-500">
              {previewUrl ? (
                <img
                  src={previewUrl}
                  alt="Selected leaf preview"
                  className="max-h-48 rounded-xl object-contain"
                />
              ) : (
                <>
                  <UploadCloud className="h-8 w-8 text-agri-600" />
                  <span className="mt-2 text-xs font-semibold text-forest-950">
                    Click to select a leaf image (JPEG, PNG, WEBP &bull; max 5 MB)
                  </span>
                  <span className="mt-1 text-[11px] text-slate-500">
                    Validated &amp; preprocessed to 224&times;224 RGB on the backend
                  </span>
                </>
              )}
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={handleFileChange}
                className="sr-only"
              />
            </label>

            <button
              type="submit"
              disabled={analyzing || !selectedFile}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
            >
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Validating &amp; Preprocessing Image...</span>
                </>
              ) : (
                <>
                  <FileImage className="h-4 w-4" />
                  <span>Analyze Leaf Image</span>
                </>
              )}
            </button>
          </form>
        </section>

        {/* Analysis Outcome */}
        <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] lg:col-span-6">
          <h2 className="mb-4 border-b border-border-subtle pb-3 font-display text-base font-bold text-forest-950">
            Analysis Result &amp; Guidance
          </h2>

          {!analysisResult ? (
            <div className="py-12 text-center text-xs text-slate-500">
              Upload a leaf image on the left to inspect preprocessing status,
              dataset coverage, candidate categories (when a trained model is
              loaded), and educational guidance.
            </div>
          ) : (
            <div className="space-y-4 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-display text-sm font-bold text-forest-950">
                  {analysisResult.crop_name}
                </span>
                <StatusBadge
                  label={analysisResult.status.replace(/_/g, " ")}
                  tone={
                    analysisResult.status === "analyzed"
                      ? "success"
                      : "warning"
                  }
                />
              </div>

              <div className="rounded-xl bg-surface-canvas p-3">
                <p className="font-semibold text-forest-950">
                  Preprocessed Image Verification
                </p>
                <p className="mt-1 text-slate-600">
                  {analysisResult.image_summary.format} ({analysisResult.image_summary.original_width}
                  &times;{analysisResult.image_summary.original_height}) &rarr;{" "}
                  {analysisResult.image_summary.preprocessed_size} &bull;{" "}
                  {(analysisResult.image_summary.file_size_bytes / 1024).toFixed(1)} KB
                </p>
              </div>

              {analysisResult.predictions?.length > 0 && (
                <div className="space-y-2 rounded-xl border border-agri-200 bg-agri-50 p-3.5">
                  <p className="font-bold text-forest-950">
                    Candidate Disease Categories (Screening Aid Only)
                  </p>
                  {analysisResult.predictions.map((pred) => (
                    <div key={pred.condition} className="flex items-center justify-between">
                      <span className="font-medium text-forest-950">{pred.condition}</span>
                      <StatusBadge
                        label={`${(pred.confidence * 100).toFixed(1)}% confidence`}
                        tone="neutral"
                      />
                    </div>
                  ))}
                </div>
              )}

              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-amber-950">
                <p className="font-bold">Limitations</p>
                <p className="mt-1 leading-relaxed">{analysisResult.limitations_note}</p>
              </div>

              <div className="rounded-xl border border-border-subtle bg-surface-canvas p-3">
                <p className="font-bold text-forest-950">
                  Educational Scouting &amp; Expert Guidance
                </p>
                <p className="mt-1 leading-relaxed text-slate-700">
                  {analysisResult.educational_guidance}
                </p>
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
            <div className="space-y-2.5 max-h-[340px] overflow-y-auto">
              {records.map((rec) => (
                <div
                  key={rec.id}
                  className="flex items-start justify-between gap-3 rounded-xl border border-border-subtle bg-surface-canvas p-3 text-xs"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-forest-950">
                        {rec.crop_name}
                      </span>
                      <StatusBadge
                        label={rec.status.replace(/_/g, " ")}
                        tone={rec.status === "analyzed" ? "success" : "warning"}
                      />
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {rec.original_filename || "leaf.jpg"} &bull;{" "}
                      {new Date(rec.created_at).toLocaleString("en-IN")}
                    </p>
                    {rec.predicted_condition && (
                      <p className="mt-1 text-[11px] font-medium text-forest-900">
                        Candidate: {rec.predicted_condition}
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
