import { Provide, Inject } from '@midwayjs/core';
import { InjectEntityModel } from '@midwayjs/typeorm';
import { Repository } from 'typeorm';
import { Task, TaskType, TaskStatus } from '../entity/task.entity';

@Provide()
export class TaskService {
  @InjectEntityModel(Task)
  taskRepository: Repository<Task>;

  /**
   * 创建任务
   */
  async create(data: Partial<Task>): Promise<Task> {
    const task = this.taskRepository.create(data);
    return await this.taskRepository.save(task);
  }

  /**
   * 根据 ID 查询任务
   */
  async findById(id: number): Promise<Task> {
    return await this.taskRepository.findOne({ where: { id } });
  }

  /**
   * 更新任务状态
   */
  async updateStatus(id: number, status: TaskStatus, progress?: number, errorLog?: string): Promise<void> {
    const updateData: any = { status };
    if (progress !== undefined) {
      updateData.progress = progress;
    }
    if (errorLog) {
      updateData.errorLog = errorLog;
    }
    await this.taskRepository.update({ id }, updateData);
  }

  /**
   * 根据媒体 ID 查询任务
   */
  async findByMediaId(mediaId: number): Promise<Task[]> {
    return await this.taskRepository.find({ 
      where: { mediaId },
      order: { createdAt: 'DESC' },
    });
  }

  /**
   * 查询所有任务（分页）
   */
  async findAll(page = 1, pageSize = 20): Promise<{ list: Task[]; total: number }> {
    const [list, total] = await this.taskRepository.findAndCount({
      skip: (page - 1) * pageSize,
      take: pageSize,
      order: { createdAt: 'DESC' },
    });
    return { list, total };
  }

  /**
   * 根据状态查询任务
   */
  async findByStatus(status: TaskStatus): Promise<Task[]> {
    return await this.taskRepository.find({ where: { status } });
  }
}
