import { Provide, Inject } from '@midwayjs/core';
import { InjectClient } from '@midwayjs/redis';
import { RedisService as MidwayRedisService } from '@midwayjs/redis';

export interface QueueMessage {
  media_id?: number;
  file_path?: string;
  [key: string]: any;
}

@Provide()
export class QueueService {
  @InjectClient()
  redis: MidwayRedisService;

  // 队列名称定义
  private readonly QUEUE_VIDEO_SPLIT = 'queue:video:split';
  private readonly QUEUE_VISION_ANALYZE = 'queue:vision:analyze';
  private readonly QUEUE_DATA_ARCHIVE = 'queue:data:archive';

  /**
   * 推送视频切分任务
   */
  async pushVideoSplitTask(data: QueueMessage): Promise<void> {
    await this.redis.rpush(this.QUEUE_VIDEO_SPLIT, JSON.stringify(data));
  }

  /**
   * 推送视觉分析任务
   */
  async pushVisionAnalyzeTask(data: QueueMessage): Promise<void> {
    await this.redis.rpush(this.QUEUE_VISION_ANALYZE, JSON.stringify(data));
  }

  /**
   * 推送数据归档任务
   */
  async pushDataArchiveTask(data: QueueMessage): Promise<void> {
    await this.redis.rpush(this.QUEUE_DATA_ARCHIVE, JSON.stringify(data));
  }

  /**
   * 获取队列长度
   */
  async getQueueLength(queueName: string): Promise<number> {
    return await this.redis.llen(queueName);
  }

  /**
   * 查看队列中的任务（不移除）
   */
  async peekQueue(queueName: string, start = 0, end = 10): Promise<any[]> {
    const items = await this.redis.lrange(queueName, start, end);
    return items.map(item => JSON.parse(item));
  }

  /**
   * 清空队列
   */
  async clearQueue(queueName: string): Promise<void> {
    await this.redis.del(queueName);
  }
}
