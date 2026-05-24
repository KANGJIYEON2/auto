import { useState } from "react";
import { getCopyHtml, deleteContent } from "../../api/interior";
import toast from "react-hot-toast";
import { Copy, Trash2, Check } from "lucide-react";

interface Content {
  id: number;
  title: string;
  body_html: string;
  body_text: string;
  seo_keywords: string | null;
  ai_model: string;
  generation_status: string;
  is_edited: boolean;
  created_at: string;
}

interface Props {
  projectId: number;
  contents: Content[];
  onRefresh: () => void;
}

export default function BlogPreview({ projectId, contents, onRefresh }: Props) {
  const [copied, setCopied] = useState<number | null>(null);

  const handleCopy = async (contentId: number) => {
    try {
      const { data } = await getCopyHtml(projectId, contentId);
      // HTML을 클립보드에 복사
      const blob = new Blob([data.html], { type: "text/html" });
      const plainBlob = new Blob([data.html], { type: "text/plain" });
      await navigator.clipboard.write([
        new ClipboardItem({
          "text/html": blob,
          "text/plain": plainBlob,
        }),
      ]);
      setCopied(contentId);
      toast.success("HTML이 복사되었습니다. 네이버 블로그 에디터에 붙여넣기하세요!");
      setTimeout(() => setCopied(null), 3000);
    } catch {
      toast.error("복사 실패. 브라우저 권한을 확인해주세요.");
    }
  };

  const handleDelete = async (contentId: number) => {
    if (!confirm("이 글을 삭제하시겠습니까?")) return;
    try {
      await deleteContent(projectId, contentId);
      toast.success("삭제되었습니다");
      onRefresh();
    } catch {
      toast.error("삭제 실패");
    }
  };

  if (contents.length === 0) {
    return (
      <p className="text-center text-gray-400 text-sm py-8">
        아직 생성된 블로그 글이 없습니다
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {contents.map((content) => (
        <div key={content.id} className="bg-white border rounded-xl overflow-hidden">
          <div className="p-4 border-b flex items-center justify-between">
            <div>
              <h3 className="font-medium text-gray-900">{content.title}</h3>
              <div className="text-xs text-gray-400 mt-1">
                {content.ai_model} / {new Date(content.created_at).toLocaleDateString("ko-KR")}
                {content.is_edited && <span className="ml-2 text-blue-500">수정됨</span>}
              </div>
              {content.seo_keywords && (
                <div className="flex gap-1 mt-2 flex-wrap">
                  {JSON.parse(content.seo_keywords).map((kw: string, i: number) => (
                    <span
                      key={i}
                      className="text-[10px] px-2 py-0.5 bg-gray-100 rounded-full text-gray-500"
                    >
                      {kw}
                    </span>
                  ))}
                </div>
              )}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => handleCopy(content.id)}
                className={`flex items-center gap-1 px-3 py-1.5 rounded-lg text-sm font-medium ${
                  copied === content.id
                    ? "bg-green-100 text-green-700"
                    : "bg-blue-600 text-white hover:bg-blue-700"
                }`}
              >
                {copied === content.id ? <Check size={14} /> : <Copy size={14} />}
                {copied === content.id ? "복사됨!" : "HTML 복사"}
              </button>
              <button
                onClick={() => handleDelete(content.id)}
                className="p-1.5 text-gray-400 hover:text-red-500"
              >
                <Trash2 size={16} />
              </button>
            </div>
          </div>
          <div
            className="p-4 prose prose-sm max-w-none text-gray-700 max-h-96 overflow-y-auto"
            dangerouslySetInnerHTML={{ __html: content.body_html }}
          />
        </div>
      ))}
    </div>
  );
}
