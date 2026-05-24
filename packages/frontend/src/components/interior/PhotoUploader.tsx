import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { getUploadUrl, registerPhoto } from "../../api/interior";
import axios from "axios";
import toast from "react-hot-toast";
import { Upload, Loader2 } from "lucide-react";

interface Props {
  projectId: number;
  onUploaded: () => void;
}

const ROOM_TYPES = ["거실", "주방", "침실", "화장실", "현관", "발코니", "서재", "기타"];

export default function PhotoUploader({ projectId, onUploaded }: Props) {
  const [uploading, setUploading] = useState(false);
  const [photoType, setPhotoType] = useState<"before" | "after" | "progress">("after");
  const [roomType, setRoomType] = useState("");

  const onDrop = useCallback(
    async (files: File[]) => {
      if (files.length === 0) return;
      setUploading(true);
      try {
        for (const file of files) {
          // 1. presigned URL 받기
          const { data: urlData } = await getUploadUrl(projectId, file.name);
          // 2. 파일 업로드 (로컬 스토리지 모드: FormData로, S3: PUT)
          if (urlData.upload_url.startsWith("/api/storage")) {
            const formData = new FormData();
            formData.append("file", file);
            await axios.post(urlData.upload_url, formData);
          } else {
            await axios.put(urlData.upload_url, file, {
              headers: { "Content-Type": file.type },
            });
          }
          // 3. DB에 등록
          await registerPhoto(projectId, {
            s3_key: urlData.s3_key,
            original_filename: file.name,
            photo_type: photoType,
            room_type: roomType || null,
          });
        }
        toast.success(`${files.length}장 업로드 완료`);
        onUploaded();
      } catch (err: any) {
        toast.error("업로드 실패: " + (err.message || "오류"));
      } finally {
        setUploading(false);
      }
    },
    [projectId, photoType, roomType, onUploaded]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "image/*": [".jpg", ".jpeg", ".png", ".webp"] },
    disabled: uploading,
  });

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <select
          value={photoType}
          onChange={(e) => setPhotoType(e.target.value as any)}
          className="border rounded-lg px-2 py-1.5 text-sm"
        >
          <option value="before">시공 전</option>
          <option value="after">시공 후</option>
          <option value="progress">시공 중</option>
        </select>
        <select
          value={roomType}
          onChange={(e) => setRoomType(e.target.value)}
          className="border rounded-lg px-2 py-1.5 text-sm"
        >
          <option value="">공간 선택</option>
          {ROOM_TYPES.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </div>
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
          isDragActive ? "border-blue-400 bg-blue-50" : "border-gray-200 hover:border-gray-300"
        } ${uploading ? "opacity-50 cursor-wait" : ""}`}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <Loader2 className="mx-auto text-blue-500 animate-spin" size={32} />
        ) : (
          <Upload className="mx-auto text-gray-300" size={32} />
        )}
        <p className="text-sm text-gray-500 mt-2">
          {uploading
            ? "업로드 중..."
            : isDragActive
            ? "여기에 놓으세요"
            : "사진을 드래그하거나 클릭해서 업로드"}
        </p>
        <p className="text-xs text-gray-300 mt-1">JPG, PNG, WebP</p>
      </div>
    </div>
  );
}
