import React, { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useProjects, Task, Subtask } from '@/contexts/ProjectContext';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Checkbox } from '@/components/ui/checkbox';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Calendar, User, CheckCircle2, Clock, Plus, Trash2, Edit2, Save, X } from 'lucide-react';
import { format } from 'date-fns';

interface TaskDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  task: Task | null;
  projectId: string;
  projectAdminId: string;
}

const TaskDetailModal: React.FC<TaskDetailModalProps> = ({
  isOpen,
  onClose,
  task,
  projectId,
  projectAdminId,
}) => {
  const { user } = useAuth();
  const { createSubtask, toggleSubtask, editSubtask, deleteSubtask } = useProjects();
  const [newSubtaskTitle, setNewSubtaskTitle] = useState('');
  const [isAdding, setIsAdding] = useState(false);
  const [editingSubtaskId, setEditingSubtaskId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState('');

  if (!task) return null;

  const subtasks: Subtask[] = task.subtasks || [];
  const completedCount = subtasks.filter(s => s.completed).length;
  const progressPercent = subtasks.length > 0 ? Math.round((completedCount / subtasks.length) * 100) : 0;

  const handleAddSubtask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSubtaskTitle.trim()) return;
    setIsAdding(true);
    const success = await createSubtask(projectId, task.id, newSubtaskTitle.trim());
    if (success) {
      setNewSubtaskTitle('');
    }
    setIsAdding(false);
  };

  const handleToggle = async (subtaskId: string) => {
    await toggleSubtask(projectId, task.id, subtaskId);
  };

  const handleStartEdit = (subtask: Subtask) => {
    setEditingSubtaskId(subtask.id);
    setEditingTitle(subtask.title);
  };

  const handleSaveEdit = async (subtaskId: string) => {
    if (!editingTitle.trim()) return;
    const success = await editSubtask(projectId, task.id, subtaskId, editingTitle.trim());
    if (success) {
      setEditingSubtaskId(null);
    }
  };

  const handleDelete = async (subtaskId: string) => {
    await deleteSubtask(projectId, task.id, subtaskId);
  };

  const priorityColors = {
    low: 'bg-blue-100 text-blue-800 border-blue-200',
    medium: 'bg-amber-100 text-amber-800 border-amber-200',
    high: 'bg-red-100 text-red-800 border-red-200',
  };

  return (
    <Dialog open={isOpen} onOpenChange={open => !open && onClose()}>
      <DialogContent className="max-w-xl max-h-[90vh] overflow-y-auto">
        <DialogHeader className="space-y-3">
          <div className="flex items-center justify-between pr-6">
            <Badge className={`${priorityColors[task.priority]} capitalize border`}>
              {task.priority} Priority
            </Badge>

            {task.completed ? (
              <span className="flex items-center text-xs font-semibold text-green-600 bg-green-50 px-2.5 py-1 rounded-full">
                <CheckCircle2 size={14} className="mr-1" /> Completed
              </span>
            ) : (
              <span className="flex items-center text-xs font-semibold text-amber-600 bg-amber-50 px-2.5 py-1 rounded-full">
                <Clock size={14} className="mr-1" /> In Progress
              </span>
            )}
          </div>

          <DialogTitle className="text-xl font-bold text-gray-900">{task.title}</DialogTitle>
          <DialogDescription className="text-gray-600 text-sm whitespace-pre-wrap">
            {task.description || 'No description provided.'}
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-2 gap-4 py-3 border-y border-gray-100 text-xs text-gray-600 my-2">
          <div className="flex items-center">
            <User size={14} className="mr-2 text-gray-400" />
            <span>Assigned: <strong className="text-gray-800">{task.assignedToName || 'Unassigned'}</strong></span>
          </div>
          <div className="flex items-center">
            <Calendar size={14} className="mr-2 text-gray-400" />
            <span>Due: <strong className="text-gray-800">{task.dueDate ? format(new Date(task.dueDate), 'MMM d, yyyy') : 'No due date'}</strong></span>
          </div>
        </div>

        {/* Subtasks Section */}
        <div className="space-y-4 pt-2">
          <div className="flex items-center justify-between">
            <h4 className="font-semibold text-sm text-gray-800">
              Subtasks & Checklist {subtasks.length > 0 && `(${completedCount}/${subtasks.length})`}
            </h4>
            {subtasks.length > 0 && (
              <span className="text-xs font-medium text-gray-500">{progressPercent}%</span>
            )}
          </div>

          {subtasks.length > 0 && (
            <Progress value={progressPercent} className="h-2 bg-gray-100" />
          )}

          <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
            {subtasks.length === 0 ? (
              <p className="text-xs text-gray-400 italic py-2">
                {isAdmin ? 'No subtasks logged by team members yet.' : 'No subtasks created yet. Add one below!'}
              </p>
            ) : (
              subtasks.map(subtask => {
                const isAdmin = Boolean(user && user.id === projectAdminId);
                const canModify = Boolean(user && user.id === subtask.createdBy);
                const isEditing = editingSubtaskId === subtask.id;

                return (
                  <div
                    key={subtask.id}
                    className={`flex items-center justify-between p-2.5 rounded-lg border text-sm transition-colors ${
                      subtask.completed ? 'bg-gray-50 border-gray-200' : 'bg-white border-gray-200'
                    }`}
                  >
                    <div className="flex items-center space-x-3 flex-1 mr-2">
                      <Checkbox
                        checked={subtask.completed}
                        disabled={!canModify}
                        onCheckedChange={() => canModify && handleToggle(subtask.id)}
                      />

                      {isEditing ? (
                        <Input
                          value={editingTitle}
                          onChange={e => setEditingTitle(e.target.value)}
                          className="h-7 text-xs flex-1"
                          autoFocus
                        />
                      ) : (
                        <div className="flex flex-col">
                          <span
                            className={`${
                              subtask.completed ? 'line-through text-gray-400' : 'text-gray-800 font-medium'
                            }`}
                          >
                            {subtask.title}
                          </span>
                          {subtask.createdByName && (
                            <span className="text-[10px] text-gray-400">by {subtask.createdByName}</span>
                          )}
                        </div>
                      )}
                    </div>

                    {canModify && (
                      <div className="flex items-center space-x-1">
                        {isEditing ? (
                          <>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-6 w-6 text-green-600 hover:text-green-700"
                              onClick={() => handleSaveEdit(subtask.id)}
                            >
                              <Save size={13} />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-6 w-6 text-gray-400 hover:text-gray-600"
                              onClick={() => setEditingSubtaskId(null)}
                            >
                              <X size={13} />
                            </Button>
                          </>
                        ) : (
                          <>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-6 w-6 text-gray-400 hover:text-blue-600"
                              onClick={() => handleStartEdit(subtask)}
                            >
                              <Edit2 size={13} />
                            </Button>
                            <Button
                              variant="ghost"
                              size="icon"
                              className="h-6 w-6 text-gray-400 hover:text-red-600"
                              onClick={() => handleDelete(subtask.id)}
                            >
                              <Trash2 size={13} />
                            </Button>
                          </>
                        )}
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>

          {/* Add Subtask Form - Restricted to Regular Members */}
          {user?.id !== projectAdminId ? (
            <form onSubmit={handleAddSubtask} className="flex gap-2 pt-2">
              <Input
                placeholder="Add a new subtask..."
                value={newSubtaskTitle}
                onChange={e => setNewSubtaskTitle(e.target.value)}
                className="h-9 text-xs"
              />
              <Button type="submit" size="sm" className="h-9 text-xs" disabled={isAdding || !newSubtaskTitle.trim()}>
                <Plus size={14} className="mr-1" /> Add
              </Button>
            </form>
          ) : (
            <p className="text-xs text-gray-400 italic pt-1">
              * Subtasks are created by project members and are read-only for admin.
            </p>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default TaskDetailModal;
