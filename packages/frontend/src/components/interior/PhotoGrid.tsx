import { Trash2, Wand2 } from "lucide-react";

interface Photo {
  id: number;
  photo_type: string;
  room_type: string | null;
  caption: string | null;
  original_filename: string;
  enhancement_status: string;
  original_url: string | null;
  enhanced_url: string | null;
  thumbnail_url: string | null;
}

interface Props {
  photos: Photo[];
  onDelete: (id: number) => void;
  onEnhance: (id: number) => void;
  showEnhanced: boolean;
}

export default function PhotoGrid({ photos, onDelete, onEnhance, showEnhanced }: Props) {
  if (photos.length === 0) {
    return (
      <p className="text-center text-gray-400 text-sm py-8">
        아직 업로드된 사진이 없습니다
      </p>
    );
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
      {photos.map((photo) => {
        const imgUrl =
          showEnhanced && photo.enhanced_url
            ? photo.enhanced_url
            : photo.thumbnail_url || photo.original_url;

        return (
          <div key={photo.id} className="relative group rounded-lg overflow-hidden bg-gray-100">
            {imgUrl ? (
              <img
                src={imgUrl}
                alt={photo.caption || photo.original_filename}
                className="w-full aspect-[4/3] object-cover"
              />
            ) : (
              <div className="w-full aspect-[4/3] flex items-center justify-center text-gray-300 text-xs">
                이미지 없음
              </div>
            )}
            {/* 오버레이 */}
            <div className="absolute inset-0 bg-black/0 group-hover:bg-black/40 transition-colors flex items-center justify-center gap-2 opacity-0 group-hover:opacity-100">
              {photo.enhancement_status === "pending" && (
                <button
                  onClick={() => onEnhance(photo.id)}
                  className="bg-white rounded-full p-2 hover:bg-blue-50"
                  title="AI 보정"
                >
                  <Wand2 size={16} className="text-blue-600" />
                </button>
              )}
              <button
                onClick={() => onDelete(photo.id)}
                className="bg-white rounded-full p-2 hover:bg-red-50"
                title="삭제"
              >
                <Trash2 size={16} className="text-red-500" />
              </button>
            </div>
            {/* 태그 */}
            <div className="absolute bottom-0 left-0 right-0 p-1.5 flex gap-1">
              <span
                className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${
                  photo.photo_type === "before"
                    ? "bg-orange-100 text-orange-700"
                    : photo.photo_type === "after"
                    ? "bg-green-100 text-green-700"
                    : "bg-gray-100 text-gray-600"
                }`}
              >
                {photo.photo_type === "before" ? "전" : photo.photo_type === "after" ? "후" : "중"}
              </span>
              {photo.room_type && (
                <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-white/80 text-gray-600">
                  {photo.room_type}
                </span>
              )}
              {photo.enhancement_status === "done" && (
                <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-blue-100 text-blue-700">
                  보정됨
                </span>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
