import axios from "axios"

import { OpenAPI } from "./core/OpenAPI"

export interface ItemSharePublic {
  id: string
  item_id: string
  shared_with_id: string
  shared_by_id: string
  permission: "read" | "edit"
  created_at: string | null
}

export interface ItemSharesPublic {
  data: ItemSharePublic[]
  count: number
}

export interface ShareLinkPublic {
  id: string
  token: string
  item_id: string
  created_by_id: string
  permission: "read" | "edit"
  is_active: boolean
  expires_at: string | null
  created_at: string | null
}

export interface ShareLinksPublic {
  data: ShareLinkPublic[]
  count: number
}

function getHeaders(): Record<string, string> {
  const token = localStorage.getItem("access_token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}

function getBaseUrl(): string {
  return OpenAPI.BASE || ""
}

export const SharesService = {
  async shareItem(
    itemId: string,
    data: { shared_with_email: string; permission: "read" | "edit" },
  ): Promise<ItemSharePublic> {
    const response = await axios.post(
      `${getBaseUrl()}/api/v1/items/${itemId}/shares/`,
      data,
      { headers: getHeaders() },
    )
    return response.data
  },

  async listShares(itemId: string): Promise<ItemSharesPublic> {
    const response = await axios.get(
      `${getBaseUrl()}/api/v1/items/${itemId}/shares/`,
      { headers: getHeaders() },
    )
    return response.data
  },

  async removeShare(itemId: string, shareId: string): Promise<{ message: string }> {
    const response = await axios.delete(
      `${getBaseUrl()}/api/v1/items/${itemId}/shares/${shareId}`,
      { headers: getHeaders() },
    )
    return response.data
  },

  async createShareLink(
    itemId: string,
    data: { permission: "read" | "edit"; expires_at?: string | null },
  ): Promise<ShareLinkPublic> {
    const response = await axios.post(
      `${getBaseUrl()}/api/v1/items/${itemId}/share-links/`,
      data,
      { headers: getHeaders() },
    )
    return response.data
  },

  async listShareLinks(itemId: string): Promise<ShareLinksPublic> {
    const response = await axios.get(
      `${getBaseUrl()}/api/v1/items/${itemId}/share-links/`,
      { headers: getHeaders() },
    )
    return response.data
  },

  async revokeShareLink(
    itemId: string,
    linkId: string,
  ): Promise<{ message: string }> {
    const response = await axios.delete(
      `${getBaseUrl()}/api/v1/items/${itemId}/share-links/${linkId}`,
      { headers: getHeaders() },
    )
    return response.data
  },
}
