'use client';

import * as React from 'react';
import {
  Upload,
  FileText,
  FileSpreadsheet,
  FileJson,
  File as FileIcon,
  CheckCircle2,
  Loader2,
  Clock,
  AlertCircle,
  Download,
  Trash2,
  X,
} from 'lucide-react';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Progress } from '@/components/ui/progress';
import { useToast } from '@/hooks/use-toast';
import {
  useFiles,
  useUploadFile,
  useDeleteFile,
  useDownloadFile,
} from '@/lib/api/hooks';
import type { File as ApiFile, FileUploadResponse } from '@/lib/api/types';
import { EmptyState } from '@/components/empty-state';
import { ErrorState } from '@/components/error-state';

const typeIcons: Record<string, typeof FileText> = {
  CSV: FileText,
  Excel: FileSpreadsheet,
  PDF: FileText,
  JSON: FileJson,
};

const statusConfig: Record<string, { icon: typeof CheckCircle2; color: string; spin?: boolean }> = {
  Processed: { icon: CheckCircle2, color: 'text-emerald-600 bg-emerald-500/10' },
  Processing: { icon: Loader2, color: 'text-amber-600 bg-amber-500/10', spin: true },
  Queued: { icon: Clock, color: 'text-muted-foreground bg-muted' },
  Error: { icon: AlertCircle, color: 'text-red-600 bg-red-500/10' },
};

const ACCEPTED_TYPES = [
  'text/csv',
  'application/vnd.ms-excel',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'application/pdf',
  'application/json',
];

const MAX_FILE_SIZE = 100 * 1024 * 1024; // 100MB

export default function FilesPage() {
  const { toast } = useToast();
  
  const { data: files = [], isLoading, error, refetch } = useFiles(1, 50);
  const uploadMutation = useUploadFile();
  const deleteMutation = useDeleteFile();
  const downloadMutation = useDownloadFile();
  
  const [dragging, setDragging] = React.useState(false);
  const [uploadingFiles, setUploadingFiles] = React.useState<Map<string, { file: File; progress: number; id?: string }>>(new Map());

  if (isLoading) {
    return (
      <div className="p-4 md:p-6 space-y-6">
        <div className="animate-pulse space-y-6">
          <div className="h-48 rounded-2xl border-2 border-dashed bg-muted/50" />
          <div className="rounded-2xl border bg-card">
            <div className="h-12 border-b px-4" />
            <div className="p-4 space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="h-16 bg-muted rounded-lg" />
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error && files.length === 0) {
    return (
      <ErrorState
        title="Failed to load files"
        message="Unable to fetch uploaded files from the server."
        onRetry={refetch}
      />
    );
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(true);
  };

  const handleDragLeave = () => setDragging(false);

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    
    const files = Array.from(e.dataTransfer.files);
    await handleFiles(files);
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (files.length > 0) {
      await handleFiles(files);
    }
    e.target.value = '';
  };

  const validateFile = (file: File): string | null => {
    if (!ACCEPTED_TYPES.includes(file.type)) {
      return `${file.name}: Unsupported file type. Allowed: CSV, Excel, PDF, JSON`;
    }
    if (file.size > MAX_FILE_SIZE) {
      return `${file.name}: File too large. Maximum size is 100MB`;
    }
    return null;
  };

  const handleFiles = async (files: File[]) => {
    for (const file of files) {
      const error = validateFile(file);
      if (error) {
        toast({ title: 'Invalid file', description: error, variant: 'destructive' });
        continue;
      }

      const uploadId = `upload-${Date.now()}-${Math.random().toString(36).slice(2)}`;
      setUploadingFiles(prev => new Map(prev).set(uploadId, { file, progress: 0 }));

      try {
        await uploadMutation.mutateAsync({
          file,
          onProgress: (progress) => {
            setUploadingFiles(prev => {
              const next = new Map(prev);
              const upload = next.get(uploadId);
              if (upload) next.set(uploadId, { ...upload, progress });
              return next;
            });
          },
        });
        
        toast({ title: 'Upload complete', description: `${file.name} uploaded successfully` });
      } catch (error: any) {
        toast({ title: 'Upload failed', description: error.message || 'Failed to upload file', variant: 'destructive' });
      } finally {
        setUploadingFiles(prev => {
          const next = new Map(prev);
          next.delete(uploadId);
          return next;
        });
        refetch();
      }
    }
  };

  const handleDownload = async (file: ApiFile) => {
    try {
      await downloadMutation.mutateAsync(file.id);
      toast({ title: 'Download started', description: `${file.filename} is downloading` });
    } catch (error: any) {
      toast({ title: 'Download failed', description: error.message, variant: 'destructive' });
    }
  };

  const handleDelete = async (file: ApiFile) => {
    if (!confirm(`Delete ${file.filename}? This action cannot be undone.`)) return;
    
    try {
      await deleteMutation.mutateAsync(file.id);
      toast({ title: 'File deleted', description: `${file.filename} has been removed` });
      refetch();
    } catch (error: any) {
      toast({ title: 'Delete failed', description: error.message, variant: 'destructive' });
    }
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileType = (filename: string, contentType: string): string => {
    if (contentType.includes('csv')) return 'CSV';
    if (contentType.includes('excel') || contentType.includes('spreadsheet')) return 'Excel';
    if (contentType.includes('pdf')) return 'PDF';
    if (contentType.includes('json')) return 'JSON';
    const ext = filename.split('.').pop()?.toLowerCase();
    if (ext === 'csv') return 'CSV';
    if (ext === 'xlsx' || ext === 'xls') return 'Excel';
    if (ext === 'pdf') return 'PDF';
    if (ext === 'json') return 'JSON';
    return 'File';
  };

  return (
    <div className="p-4 md:p-6 space-y-6">
      {/* Upload area */}
      <div className="relative">
        <input
          type="file"
          multiple
          accept={ACCEPTED_TYPES.join(',')}
          onChange={handleFileSelect}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          id="file-upload"
        />
        <label htmlFor="file-upload" className="cursor-pointer">
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={cn(
              'relative flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-12 text-center transition-all',
              dragging
                ? 'border-primary bg-primary/5'
                : 'border-muted-foreground/25 hover:border-primary/30 hover:bg-muted/30'
            )}
          >
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10">
              <Upload className="h-8 w-8 text-primary" />
            </div>
            <h3 className="mt-4 text-lg font-semibold">Drag and drop files here</h3>
            <p className="mt-1 text-sm text-muted-foreground">
              or click to browse from your computer
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
              {['CSV', 'Excel', 'PDF', 'JSON'].map((type) => (
                <Badge key={type} variant="secondary" className="text-xs">
                  {type}
                </Badge>
              ))}
            </div>
            <p className="mt-3 text-xs text-muted-foreground">Max file size: 100MB</p>
          </div>
        </label>
      </div>

      {/* Upload progress */}
      {uploadingFiles.size > 0 && (
        <div className="rounded-2xl border bg-card p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Uploading {uploadingFiles.size} file(s)</h3>
            <Button variant="ghost" size="icon" onClick={() => { setUploadingFiles(new Map()); }}>
              <X className="h-4 w-4" />
            </Button>
          </div>
          {Array.from(uploadingFiles.entries()).map(([id, { file, progress }]) => (
            <div key={id} className="space-y-1">
              <div className="flex items-center justify-between text-sm">
                <span className="truncate max-w-[200px]">{file.name}</span>
                <span className="text-muted-foreground">{Math.round(progress)}%</span>
              </div>
              <Progress value={progress} className="h-2" />
            </div>
          ))}
        </div>
      )}

      {/* Uploaded files */}
      <div className="rounded-2xl border bg-card">
        <div className="flex items-center justify-between border-b px-4 py-3">
          <h3 className="text-sm font-semibold">Uploaded Files</h3>
          <span className="text-xs text-muted-foreground">{files.length} files</span>
        </div>
        <ScrollArea className="max-h-[500px]">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Name</TableHead>
                <TableHead className="hidden sm:table-cell">Type</TableHead>
                <TableHead className="hidden md:table-cell">Size</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="hidden lg:table-cell">Uploaded</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {files.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="py-12 text-center text-sm text-muted-foreground">
                    No files uploaded yet. Drag and drop files above to get started.
                  </TableCell>
                </TableRow>
              ) : (
                files.map((file: ApiFile, i: number) => {
                  const type = getFileType(file.filename, file.content_type);
                  const Icon = typeIcons[type] ?? FileIcon;
                  const status = statusConfig[file.status] || { icon: AlertCircle, color: 'text-muted-foreground bg-muted' };
                  return (
                    <TableRow key={`${file.id}-${i}`}>
                      <TableCell>
                        <div className="flex items-center gap-2.5">
                          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-muted">
                            <Icon className="h-4 w-4 text-muted-foreground" />
                          </div>
                          <span className="text-sm font-medium truncate max-w-[200px]">{file.filename}</span>
                        </div>
                      </TableCell>
                      <TableCell className="hidden sm:table-cell">
                        <Badge variant="secondary" className="text-xs">{type}</Badge>
                      </TableCell>
                      <TableCell className="hidden md:table-cell text-sm text-muted-foreground">
                        {formatFileSize(file.size_bytes)}
                      </TableCell>
                      <TableCell>
                        <Badge variant="secondary" className={cn('gap-1 text-xs', status.color)}>
                          <status.icon className={cn('h-3 w-3', status.spin && 'animate-spin')} />
                          {file.status}
                        </Badge>
                      </TableCell>
                      <TableCell className="hidden lg:table-cell text-sm text-muted-foreground">
                        {new Date(file.created_at).toLocaleDateString()}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-1">
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            onClick={() => handleDownload(file)}
                            disabled={file.status !== 'Processed'}
                          >
                            <Download className="h-3.5 w-3.5 text-muted-foreground" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-8 w-8"
                            onClick={() => handleDelete(file)}
                            disabled={deleteMutation.isPending}
                          >
                            <Trash2 className="h-3.5 w-3.5 text-muted-foreground hover:text-red-500" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  );
                }))}
            </TableBody>
          </Table>
        </ScrollArea>
      </div>
    </div>
  );
}