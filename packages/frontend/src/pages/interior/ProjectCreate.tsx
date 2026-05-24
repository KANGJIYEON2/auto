import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { createProject } from "../../api/interior";
import toast from "react-hot-toast";

const STYLES = ["모던", "북유럽", "클래식", "미니멀", "내추럴", "인더스트리얼", "한국형"];
const BUILDING_TYPES = ["아파트", "빌라", "오피스텔", "주택", "상가", "사무실"];

export default function ProjectCreate() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    area_pyeong: "",
    style: "",
    region: "",
    building_type: "",
    duration_days: "",
    budget_range: "",
    description: "",
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim()) {
      toast.error("프로젝트 제목을 입력해주세요");
      return;
    }
    try {
      const payload: Record<string, unknown> = { title: form.title };
      if (form.area_pyeong) payload.area_pyeong = parseFloat(form.area_pyeong);
      if (form.style) payload.style = form.style;
      if (form.region) payload.region = form.region;
      if (form.building_type) payload.building_type = form.building_type;
      if (form.duration_days) payload.duration_days = parseInt(form.duration_days);
      if (form.budget_range) payload.budget_range = form.budget_range;
      if (form.description) payload.description = form.description;

      const { data } = await createProject(payload);
      toast.success("프로젝트가 생성되었습니다");
      navigate(`/projects/${data.id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "생성 실패");
    }
  };

  const set = (key: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  return (
    <div className="max-w-lg mx-auto">
      <h1 className="text-xl font-bold mb-6">새 시공 프로젝트</h1>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            프로젝트 제목 *
          </label>
          <input
            type="text"
            value={form.title}
            onChange={set("title")}
            placeholder="예: 강남 30평 아파트 모던 인테리어"
            className="w-full border rounded-lg px-3 py-2 text-sm"
            required
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">지역</label>
            <input
              type="text"
              value={form.region}
              onChange={set("region")}
              placeholder="서울 강남구"
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">면적(평)</label>
            <input
              type="number"
              value={form.area_pyeong}
              onChange={set("area_pyeong")}
              placeholder="30"
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">스타일</label>
            <select value={form.style} onChange={set("style")} className="w-full border rounded-lg px-3 py-2 text-sm">
              <option value="">선택</option>
              {STYLES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">건물 유형</label>
            <select value={form.building_type} onChange={set("building_type")} className="w-full border rounded-lg px-3 py-2 text-sm">
              <option value="">선택</option>
              {BUILDING_TYPES.map((b) => <option key={b} value={b}>{b}</option>)}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">시공 기간(일)</label>
            <input
              type="number"
              value={form.duration_days}
              onChange={set("duration_days")}
              placeholder="30"
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">예산 범위</label>
            <input
              type="text"
              value={form.budget_range}
              onChange={set("budget_range")}
              placeholder="3000-5000만원"
              className="w-full border rounded-lg px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">설명</label>
          <textarea
            value={form.description}
            onChange={set("description")}
            placeholder="시공 특이사항, 고객 요청 등"
            rows={3}
            className="w-full border rounded-lg px-3 py-2 text-sm"
          />
        </div>

        <button
          type="submit"
          className="w-full bg-blue-600 text-white rounded-lg py-2.5 font-medium hover:bg-blue-700"
        >
          프로젝트 생성
        </button>
      </form>
    </div>
  );
}
