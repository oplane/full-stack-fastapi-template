import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Download, FileText, Trash2, Upload } from "lucide-react"
import { useRef, useState } from "react"

import {
  type AttachmentPublic,
  AttachmentsService,
} from "@/client/attachments"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { DropdownMenuItem } from "@/components/ui/dropdown-menu"
import { LoadingButton } from "@/components/ui/loading-button"
import useCustomToast from "@/hooks/useCustomToast"

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

interface AttachmentsListProps {
  itemId: string
  onSuccess?: () => void
}

const AttachmentsList = ({ itemId, onSuccess }: AttachmentsListProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const { data: attachments, isLoading } = useQuery({
    queryKey: ["attachments", itemId],
    queryFn: () => AttachmentsService.listAttachments(itemId),
    enabled: isOpen,
  })

  const uploadMutation = useMutation({
    mutationFn: (file: File) =>
      AttachmentsService.uploadAttachment(itemId, file),
    onSuccess: () => {
      showSuccessToast("File uploaded successfully")
      queryClient.invalidateQueries({ queryKey: ["attachments", itemId] })
    },
    onError: (err: Error) => {
      showErrorToast(err.message || "Failed to upload file")
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (attachmentId: string) =>
      AttachmentsService.deleteAttachment(itemId, attachmentId),
    onSuccess: () => {
      showSuccessToast("Attachment deleted")
      queryClient.invalidateQueries({ queryKey: ["attachments", itemId] })
    },
    onError: (err: Error) => {
      showErrorToast(err.message || "Failed to delete attachment")
    },
  })

  const handleDownload = async (attachment: AttachmentPublic) => {
    try {
      const blob = await AttachmentsService.downloadAttachment(
        itemId,
        attachment.id,
      )
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = attachment.filename
      a.click()
      URL.revokeObjectURL(url)
    } catch {
      showErrorToast("Failed to download file")
    }
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      uploadMutation.mutate(file)
      e.target.value = ""
    }
  }

  return (
    <Dialog open={isOpen} onOpenChange={setIsOpen}>
      <DropdownMenuItem
        onSelect={(e) => e.preventDefault()}
        onClick={() => setIsOpen(true)}
      >
        <FileText />
        Attachments
      </DropdownMenuItem>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Attachments</DialogTitle>
          <DialogDescription>
            Manage file attachments for this item.
          </DialogDescription>
        </DialogHeader>

        <div className="py-4 space-y-3">
          <input
            type="file"
            ref={fileInputRef}
            className="hidden"
            onChange={handleFileChange}
          />
          <LoadingButton
            variant="outline"
            className="w-full"
            loading={uploadMutation.isPending}
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload className="mr-2 h-4 w-4" />
            Upload File
          </LoadingButton>

          {isLoading && (
            <p className="text-sm text-muted-foreground text-center">
              Loading...
            </p>
          )}

          {attachments && attachments.data.length === 0 && (
            <p className="text-sm text-muted-foreground text-center py-4">
              No attachments yet
            </p>
          )}

          {attachments?.data.map((attachment) => (
            <div
              key={attachment.id}
              className="flex items-center justify-between gap-2 rounded-md border p-3"
            >
              <div className="flex items-center gap-2 min-w-0">
                <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
                <div className="min-w-0">
                  <p className="text-sm font-medium truncate">
                    {attachment.filename}
                  </p>
                  <div className="flex gap-2">
                    <Badge variant="secondary" className="text-xs">
                      {attachment.content_type}
                    </Badge>
                    <span className="text-xs text-muted-foreground">
                      {formatFileSize(attachment.size)}
                    </span>
                  </div>
                </div>
              </div>
              <div className="flex gap-1 shrink-0">
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8"
                  onClick={() => handleDownload(attachment)}
                >
                  <Download className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 text-destructive"
                  disabled={deleteMutation.isPending}
                  onClick={() => deleteMutation.mutate(attachment.id)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </div>
          ))}
        </div>

        <DialogFooter>
          <DialogClose asChild>
            <Button
              variant="outline"
              onClick={() => {
                onSuccess?.()
              }}
            >
              Close
            </Button>
          </DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default AttachmentsList
