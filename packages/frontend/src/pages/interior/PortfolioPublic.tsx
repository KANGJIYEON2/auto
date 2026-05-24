import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getPublicPortfolio } from "../../api/interior";

export default function PortfolioPublic() {
  const { slug } = useParams<{ slug: string }>();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!slug) return;
    getPublicPortfolio(slug)
      .then((res) => setData(res.data))
      .catch(() => setError(true));
  }, [slug]);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-300 mb-2">404</h1>
          <p className="text-gray-500">포트폴리오를 찾을 수 없습니다</p>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <p className="text-gray-400">불러오는 중...</p>
      </div>
    );
  }

  const { project, photos, before_after_pairs } = data;

  return (
    <div className="min-h-screen bg-white">
      {/* 히어로 */}
      <div className="bg-gray-900 text-white py-16 px-4">
        <div className="max-w-3xl mx-auto text-center">
          <h1 className="text-3xl font-bold mb-3">
            {data.portfolio?.display_title || project.title}
          </h1>
          <p className="text-gray-400">
            {[project.region, project.area_pyeong && `${project.area_pyeong}평`, project.style]
              .filter(Boolean)
              .join(" / ")}
          </p>
          {data.portfolio?.display_description && (
            <p className="text-gray-300 mt-4 text-sm leading-relaxed">
              {data.portfolio.display_description}
            </p>
          )}
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 py-12">
        {/* Before/After */}
        {before_after_pairs.length > 0 && (
          <section className="mb-16">
            <h2 className="text-xl font-bold text-center mb-8">Before & After</h2>
            <div className="space-y-8">
              {before_after_pairs.map((pair: any, i: number) => (
                <div key={i}>
                  <h3 className="text-sm font-medium text-gray-500 mb-3 text-center">
                    {pair.room_type}
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    {pair.before && (
                      <div>
                        <img
                          src={pair.before.enhanced_url || pair.before.original_url}
                          alt={`${pair.room_type} 시공 전`}
                          className="w-full rounded-lg"
                        />
                        <p className="text-xs text-center text-gray-400 mt-1">Before</p>
                      </div>
                    )}
                    {pair.after && (
                      <div>
                        <img
                          src={pair.after.enhanced_url || pair.after.original_url}
                          alt={`${pair.room_type} 시공 후`}
                          className="w-full rounded-lg"
                        />
                        <p className="text-xs text-center text-gray-400 mt-1">After</p>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 전체 사진 */}
        <section>
          <h2 className="text-xl font-bold text-center mb-8">시공 갤러리</h2>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {photos
              .filter((p: any) => p.photo_type === "after")
              .map((photo: any) => (
                <img
                  key={photo.id}
                  src={photo.enhanced_url || photo.original_url}
                  alt={photo.caption || photo.room_type || "시공 사진"}
                  className="w-full rounded-lg aspect-[4/3] object-cover"
                />
              ))}
          </div>
        </section>

        {/* 시공 정보 */}
        <section className="mt-16 bg-gray-50 rounded-xl p-6">
          <h2 className="text-lg font-bold mb-4">시공 정보</h2>
          <div className="grid grid-cols-2 gap-4 text-sm">
            {project.region && (
              <div><span className="text-gray-400">지역</span> <span className="ml-2">{project.region}</span></div>
            )}
            {project.area_pyeong && (
              <div><span className="text-gray-400">면적</span> <span className="ml-2">{project.area_pyeong}평</span></div>
            )}
            {project.building_type && (
              <div><span className="text-gray-400">건물</span> <span className="ml-2">{project.building_type}</span></div>
            )}
            {project.style && (
              <div><span className="text-gray-400">스타일</span> <span className="ml-2">{project.style}</span></div>
            )}
            {project.duration_days && (
              <div><span className="text-gray-400">시공기간</span> <span className="ml-2">{project.duration_days}일</span></div>
            )}
            {project.budget_range && (
              <div><span className="text-gray-400">예산</span> <span className="ml-2">{project.budget_range}</span></div>
            )}
          </div>
          {project.description && (
            <p className="mt-4 text-sm text-gray-600">{project.description}</p>
          )}
        </section>
      </div>

      <footer className="border-t py-6 text-center text-xs text-gray-400">
        인테리어 마케팅 자동화로 생성된 포트폴리오
      </footer>
    </div>
  );
}
