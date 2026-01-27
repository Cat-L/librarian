import { Controller, Get, Post, Body, Query, Inject } from '@midwayjs/core';
import { TaskService } from '../service/task.service';
import { QueueService } from '../service/queue.service';

@Controller('/api/task')
export class TaskController {
  @Inject()
  taskService: TaskService;

  @Inject()
  queueService: QueueService;

  /**
   * 获取任务列表（分页）
   */
  @Get('/list')
  async list(@Query('page') page = 1, @Query('pageSize') pageSize = 20) {
    const result = await this.taskService.findAll(Number(page), Number(pageSize));
    return {
      success: true,
      data: result,
    };
  }

  /**
   * 获取任务详情
   */
  @Get('/detail')
  async detail(@Query('id') id: number) {
    const task = await this.taskService.findById(Number(id));
    return {
      success: true,
      data: task,
    };
  }

  /**
   * 根据媒体 ID 获取任务列表
   */
  @Get('/by-media')
  async byMedia(@Query('mediaId') mediaId: number) {
    const tasks = await this.taskService.findByMediaId(Number(mediaId));
    return {
      success: true,
      data: tasks,
    };
  }

  /**
   * 获取队列状态
   */
  @Get('/queue-status')
  async queueStatus() {
    const queues = [
      'queue:video:split',
      'queue:vision:analyze',
      'queue:data:archive',
    ];

    const status = await Promise.all(
      queues.map(async (queueName) => {
        const length = await this.queueService.getQueueLength(queueName);
        const tasks = await this.queueService.peekQueue(queueName, 0, 5);
        return {
          name: queueName,
          length,
          preview: tasks,
        };
      })
    );

    return {
      success: true,
      data: status,
    };
  }

  /**
   * 清空指定队列
   */
  @Post('/clear-queue')
  async clearQueue(@Body() body: { queueName: string }) {
    await this.queueService.clearQueue(body.queueName);
    return {
      success: true,
      message: `Queue ${body.queueName} cleared`,
    };
  }
}
