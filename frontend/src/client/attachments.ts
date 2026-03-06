import axios from "axios"

import { OpenAPI } from "./core/OpenAPI"

export interface AttachmentPublic {
  id: string
  filename: string
  content_type: string
  size: number
  item_id: string
  uploaded_by: string
  created_at: string | null
}

export interface AttachmentsPublic {
  data: AttachmentPublic[]
  count: number
}

function getHeaders(): Record<string, string> {
  const token = localStorage.getItem("access_token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

function getBaseUrl(): string {
  return OpenAPI.BASE || ""
}

export const AttachmentsService = {
  async uploadAttachment(
    itemId: string,
    file: File,
  ): Promise<AttachmentPublic> {
    const formData = new FormData()
    formData.append("file", file)
    const response = await axios.post(
      `${getBaseUrl()}/api/v1/items/${itemId}/attachments/`,
      formData,
      {
        headers: {
          ...getHeaders(),
          "Content-Type": "multipart/form-data",
        },
      },
    )
    return response.data
  },

  async listAttachments(itemId: string): Promise<AttachmentsPublic> {
    const response = await axios.get(
      `${getBaseUrl()}/api/v1/items/${itemId}/attachments/`,
      { headers: getHeaders() },
    )
    return response.data
  },

  async downloadAttachment(itemId: string, attachmentId: string): Promise<Blob> {
    const response = await axios.get(
      `${getBaseUrl()}/api/v1/items/${itemId}/attachments/${attachmentId}/download`,
      { headers: getHeaders(), responseType: "blob" },
    )
    return response.data
  },

  async deleteAttachment(
    itemId: string,
    attachmentId: string,
  ): Promise<{ message: string }> {
    const response = await axios.delete(
      `${getBaseUrl()}/api/v1/items/${itemId}/attachments/${attachmentId}`,
      { headers: getHeaders() },
    )
    return response.data
  },
}
