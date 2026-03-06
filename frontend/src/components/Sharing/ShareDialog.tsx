import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { Check, Copy, Link, Trash2, UserPlus, Users } from "lucide-react"
import { useState } from "react"

import {
  type ItemSharePublic,
  type ShareLinkPublic,
  SharesService,
} from "@/client/shares"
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
import { Input } from "@/components/ui/input"
import { LoadingButton } from "@/components/ui/loading-button"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useCopyToClipboard } from "@/hooks/useCopyToClipboard"
import useCustomToast from "@/hooks/useCustomToast"

interface ShareDialogProps {
  itemId: string
  onSuccess?: () => void
}

function CopyToken({ token }: { token: string }) {
  const [copiedText, copy] = useCopyToClipboard()
  const shareUrl = `${window.location.origin}/shared/${token}`
  const isCopied = copiedText === shareUrl

  return (
    <Button
      variant="ghost"
      size="icon"
      className="h-8 w-8 shrink-0"
      onClick={() => copy(shareUrl)}
    >
      {isCopied ? (
        <Check className="h-4 w-4 text-green-500" />
      ) : (
        <Copy className="h-4 w-4" />
      )}
    </Button>
  )
}

function ShareRow({
  share,
  itemId,
}: {
  share: ItemSharePublic
  itemId: string
}) {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const removeMutation = useMutation({
    mutationFn: () => SharesService.removeShare(itemId, share.id),
    onSuccess: () => {
      showSuccessToast("Share removed")
      queryClient.invalidateQueries({ queryKey: ["shares", itemId] })
    },
    onError: (err: Error) => showErrorToast(err.message),
  })

  return (
    <div className="flex items-center justify-between gap-2 rounded-md border p-3">
      <div className="min-w-0">
        <p className="text-sm font-mono truncate">{share.shared_with_id}</p>
        <Badge variant="secondary" className="text-xs mt-1">
          {share.permission}
        </Badge>
      </div>
      <Button
        variant="ghost"
        size="icon"
        className="h-8 w-8 text-destructive shrink-0"
        disabled={removeMutation.isPending}
        onClick={() => removeMutation.mutate()}
      >
        <Trash2 className="h-4 w-4" />
      </Button>
    </div>
  )
}

function LinkRow({
  link,
  itemId,
}: {
  link: ShareLinkPublic
  itemId: string
}) {
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const revokeMutation = useMutation({
    mutationFn: () => SharesService.revokeShareLink(itemId, link.id),
    onSuccess: () => {
      showSuccessToast("Link revoked")
      queryClient.invalidateQueries({ queryKey: ["share-links", itemId] })
    },
    onError: (err: Error) => showErrorToast(err.message),
  })

  return (
    <div className="flex items-center justify-between gap-2 rounded-md border p-3">
      <div className="min-w-0">
        <div className="flex items-center gap-1.5">
          <p className="text-sm font-mono truncate">
            ...{link.token.slice(-12)}
          </p>
          <CopyToken token={link.token} />
        </div>
        <div className="flex gap-2 mt-1">
          <Badge variant="secondary" className="text-xs">
            {link.permission}
          </Badge>
          {!link.is_active && (
            <Badge variant="destructive" className="text-xs">
              revoked
            </Badge>
          )}
          {link.expires_at && (
            <span className="text-xs text-muted-foreground">
              expires {new Date(link.expires_at).toLocaleDateString()}
            </span>
          )}
        </div>
      </div>
      {link.is_active && (
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8 text-destructive shrink-0"
          disabled={revokeMutation.isPending}
          onClick={() => revokeMutation.mutate()}
        >
          <Trash2 className="h-4 w-4" />
        </Button>
      )}
    </div>
  )
}

const ShareDialog = ({ itemId, onSuccess }: ShareDialogProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const [email, setEmail] = useState("")
  const [permission, setPermission] = useState<"read" | "edit">("read")
  const queryClient = useQueryClient()
  const { showSuccessToast, showErrorToast } = useCustomToast()

  const { data: shares } = useQuery({
    queryKey: ["shares", itemId],
    queryFn: () => SharesService.listShares(itemId),
    enabled: isOpen,
  })

  const { data: links } = useQuery({
    queryKey: ["share-links", itemId],
    queryFn: () => SharesService.listShareLinks(itemId),
    enabled: isOpen,
  })

  const shareMutation = useMutation({
    mutationFn: () =>
      SharesService.shareItem(itemId, {
        shared_with_email: email,
        permission,
      }),
    onSuccess: () => {
      showSuccessToast("Item shared successfully")
      setEmail("")
      queryClient.invalidateQueries({ queryKey: ["shares", itemId] })
    },
    onError: (err: Error) => showErrorToast(err.message || "Failed to share"),
  })

  const linkMutation = useMutation({
    mutationFn: () =>
      SharesService.createShareLink(itemId, { permission }),
    onSuccess: () => {
      showSuccessToast("Share link created")
      queryClient.invalidateQueries({ queryKey: ["share-links", itemId] })
    },
    onError: (err: Error) =>
      showErrorToast(err.message || "Failed to create link"),
  })

  return (
    <Dialog open={isOpen} onOpenChange={setIsOpen}>
      <DropdownMenuItem
        onSelect={(e) => e.preventDefault()}
        onClick={() => setIsOpen(true)}
      >
        <Users />
        Share
      </DropdownMenuItem>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>Share Item</DialogTitle>
          <DialogDescription>
            Share this item with other users or create a shareable link.
          </DialogDescription>
        </DialogHeader>

        <Tabs defaultValue="people">
          <TabsList className="w-full">
            <TabsTrigger value="people" className="flex-1">
              <UserPlus className="h-4 w-4 mr-1" />
              People
            </TabsTrigger>
            <TabsTrigger value="links" className="flex-1">
              <Link className="h-4 w-4 mr-1" />
              Links
            </TabsTrigger>
          </TabsList>

          <TabsContent value="people" className="space-y-3 mt-3">
            <div className="flex gap-2">
              <Input
                placeholder="user@example.com"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="flex-1"
              />
              <Select
                value={permission}
                onValueChange={(v) => setPermission(v as "read" | "edit")}
              >
                <SelectTrigger className="w-24">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="read">Read</SelectItem>
                  <SelectItem value="edit">Edit</SelectItem>
                </SelectContent>
              </Select>
              <LoadingButton
                loading={shareMutation.isPending}
                disabled={!email}
                onClick={() => shareMutation.mutate()}
              >
                Share
              </LoadingButton>
            </div>

            {shares?.data.map((share) => (
              <ShareRow key={share.id} share={share} itemId={itemId} />
            ))}
            {shares && shares.data.length === 0 && (
              <p className="text-sm text-muted-foreground text-center py-4">
                Not shared with anyone yet
              </p>
            )}
          </TabsContent>

          <TabsContent value="links" className="space-y-3 mt-3">
            <div className="flex gap-2">
              <Select
                value={permission}
                onValueChange={(v) => setPermission(v as "read" | "edit")}
              >
                <SelectTrigger className="w-24">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="read">Read</SelectItem>
                  <SelectItem value="edit">Edit</SelectItem>
                </SelectContent>
              </Select>
              <LoadingButton
                loading={linkMutation.isPending}
                onClick={() => linkMutation.mutate()}
                className="flex-1"
              >
                <Link className="h-4 w-4 mr-1" />
                Create Link
              </LoadingButton>
            </div>

            {links?.data.map((link) => (
              <LinkRow key={link.id} link={link} itemId={itemId} />
            ))}
            {links && links.data.length === 0 && (
              <p className="text-sm text-muted-foreground text-center py-4">
                No share links yet
              </p>
            )}
          </TabsContent>
        </Tabs>

        <DialogFooter>
          <DialogClose asChild>
            <Button
              variant="outline"
              onClick={() => onSuccess?.()}
            >
              Close
            </Button>
          </DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

export default ShareDialog
