import api from "./client";

const BASE = "/tools/interior";

// 프로젝트
export const createProject = (data: Record<string, unknown>) =>
  api.post(`${BASE}/projects`, data);

export const getProjects = (skip = 0, limit = 20) =>
  api.get(`${BASE}/projects`, { params: { skip, limit } });

export const getProject = (id: number) =>
  api.get(`${BASE}/projects/${id}`);

export const updateProject = (id: number, data: Record<string, unknown>) =>
  api.put(`${BASE}/projects/${id}`, data);

export const deleteProject = (id: number) =>
  api.delete(`${BASE}/projects/${id}`);

// 사진
export const getUploadUrl = (projectId: number, filename: string) =>
  api.post(`${BASE}/projects/${projectId}/photos/upload-url`, null, {
    params: { filename },
  });

export const registerPhoto = (projectId: number, data: Record<string, unknown>) =>
  api.post(`${BASE}/projects/${projectId}/photos`, data);

export const getPhotos = (projectId: number) =>
  api.get(`${BASE}/projects/${projectId}/photos`);

export const deletePhoto = (projectId: number, photoId: number) =>
  api.delete(`${BASE}/projects/${projectId}/photos/${photoId}`);

export const enhancePhoto = (projectId: number, photoId: number) =>
  api.post(`${BASE}/projects/${projectId}/photos/${photoId}/enhance`);

export const enhanceAllPhotos = (projectId: number) =>
  api.post(`${BASE}/projects/${projectId}/photos/enhance-all`);

export const getBeforeAfter = (projectId: number) =>
  api.get(`${BASE}/projects/${projectId}/photos/before-after`);

// 콘텐츠
export const generateBlog = (projectId: number, tone = "professional") =>
  api.post(`${BASE}/projects/${projectId}/generate-blog`, { tone });

export const getContents = (projectId: number) =>
  api.get(`${BASE}/projects/${projectId}/contents`);

export const getContent = (projectId: number, contentId: number) =>
  api.get(`${BASE}/projects/${projectId}/contents/${contentId}`);

export const updateContent = (projectId: number, contentId: number, data: Record<string, unknown>) =>
  api.put(`${BASE}/projects/${projectId}/contents/${contentId}`, data);

export const deleteContent = (projectId: number, contentId: number) =>
  api.delete(`${BASE}/projects/${projectId}/contents/${contentId}`);

export const getCopyHtml = (projectId: number, contentId: number) =>
  api.get(`${BASE}/projects/${projectId}/contents/${contentId}/copy-html`);

// 포트폴리오
export const createPortfolio = (projectId: number, data: Record<string, unknown>) =>
  api.post(`${BASE}/projects/${projectId}/portfolio`, data);

export const updatePortfolio = (projectId: number, data: Record<string, unknown>) =>
  api.put(`${BASE}/projects/${projectId}/portfolio`, data);

export const getPublicPortfolio = (slug: string) =>
  api.get(`${BASE}/portfolio/${slug}`);
