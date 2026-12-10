import { FileCheck2, UploadCloud } from 'lucide-react';
import { useRef, useState } from 'react';

interface MediaUploaderProps {
  accept: string;
  allowedExtensions: string[];
  maxSizeBytes: number;
  mediaLabel: string;
  selectedFile: File | null;
  disabled?: boolean;
  onFileSelected: (file: File) => void;
  onValidationError: (message: string) => void;
}

export function MediaUploader({
  accept,
  allowedExtensions,
  maxSizeBytes,
  mediaLabel,
  selectedFile,
  disabled = false,
  onFileSelected,
  onValidationError,
}: MediaUploaderProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);

  const validateAndSelect = (file: File) => {
    const ext = file.name.includes('.')
      ? `.${file.name.split('.').pop()?.toLowerCase() ?? ''}`
      : '';
    if (!allowedExtensions.includes(ext)) {
      onValidationError(
        `Unsupported file format "${ext || 'unknown'}". Allowed formats: ${allowedExtensions.join(', ')}.`,
      );
      return;
    }
    if (file.size === 0) {
      onValidationError('Selected file is empty (0 bytes).');
      return;
    }
    if (file.size > maxSizeBytes) {
      const maxMb = Math.round(maxSizeBytes / (1024 * 1024));
      onValidationError(`File exceeds the ${maxMb} MB maximum upload limit.`);
      return;
    }
    onFileSelected(file);
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    if (disabled) return;
    const file = event.dataTransfer.files?.[0];
    if (file) validateAndSelect(file);
  };

  const formatSize = (bytes: number) => {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => !disabled && inputRef.current?.click()}
      className={`cursor-pointer rounded-2xl border-2 border-dashed p-7 text-center transition-all duration-150 ${
        disabled
          ? 'cursor-not-allowed border-[#E2EBE8] bg-[#F4F8F7] opacity-60'
          : dragging
            ? 'border-[#00BFA6] bg-[#00BFA6]/8 shadow-xs'
            : selectedFile
              ? 'border-[#00BFA6]/60 bg-[#F4F8F7]/60 hover:border-[#00BFA6]'
              : 'border-[#E2EBE8] bg-[#F4F8F7]/40 hover:border-[#35B8E8] hover:bg-[#35B8E8]/5'
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        disabled={disabled}
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) validateAndSelect(file);
          e.target.value = '';
        }}
      />

      <div
        className={`mx-auto flex h-13 w-13 items-center justify-center rounded-2xl transition-colors ${
          selectedFile
            ? 'bg-[#00BFA6]/15 text-[#009985] ring-1 ring-[#00BFA6]/30'
            : 'bg-[#123B46]/8 text-[#123B46]'
        }`}
      >
        {selectedFile ? <FileCheck2 className="h-6 w-6" /> : <UploadCloud className="h-6 w-6" />}
      </div>

      {selectedFile ? (
        <div className="mt-3.5">
          <p className="text-sm font-semibold text-[#172B35]">{selectedFile.name}</p>
          <p className="mt-1 text-xs text-[#647780]">
            {formatSize(selectedFile.size)} • Click or drag another file to replace
          </p>
        </div>
      ) : (
        <div className="mt-3.5">
          <p className="text-sm font-semibold text-[#172B35]">
            Drag and drop {mediaLabel}, or{' '}
            <span className="text-[#009985] underline decoration-[#00BFA6]/50 underline-offset-2">
              browse files
            </span>
          </p>
          <p className="mt-1.5 text-xs text-[#647780]">
            Supported: {allowedExtensions.join(', ')} • Max {Math.round(maxSizeBytes / (1024 * 1024))} MB
          </p>
        </div>
      )}
    </div>
  );
}
