import { Controller, Post, Get, Body, Query, Inject } from '@midwayjs/core';
import { MediaService } from '../service/media.service';
import { QueueService } from '../service/queue.service';
import { Media, MediaStatus } from '../entity/media.entity';

@Controller('/api/media')
export class MediaController {
  @Inject()
  mediaService: MediaService;

  @Inject()
  queueService: QueueService;

  /**
   * 上传媒体（创建记录并触发处理）
   */
  @Post('/upload')
  async upload(@Body() body: { filename: string; path: string; duration?: number }) {
    // 1. 创建媒体记录
    const media = await this.mediaService.create({
      filename: body.filename,
      path: body.path,
      duration: body.duration,
      status: MediaStatus.PENDING,
    });

    // 2. 推送视频切分任务到队列
    await this.queueService.pushVideoSplitTask({
      media_id: media.id,
      file_path: body.path,
      threshold: 27.0,
      min_scene_len: 1.0,
    });

    return {
      success: true,
      message: 'Media uploaded and processing started',
      data: media,
    };
  }

  /**
   * 获取媒体列表（分页）
   */
  @Get('/list')
  async list(@Query('page') page = 1, @Query('pageSize') pageSize = 20) {
    const result = await this.mediaService.findAll(Number(page), Number(pageSize));
    return {
      success: true,
      data: result,
    };
  }

  /**
   * 获取单个媒体详情
   */
  @Get('/detail')
  async detail(@Query('id') id: number) {
    const media = await this.mediaService.findById(Number(id));
    return {
      success: true,
      data: media,
    };
  }

  /**
   * 手动触发重新处理
   */
  @Post('/reprocess')
  async reprocess(@Body() body: { id: number }) {
    const media = await this.mediaService.findById(body.id);
    
    if (!media) {
      return {
        success: false,
        message: 'Media not found',
      };
    }

    // 更新状态为 PENDING
    await this.mediaService.updateStatus(media.id, MediaStatus.PENDING);

    // 重新推送任务
    await this.queueService.pushVideoSplitTask({
      media_id: media.id,
      file_path: media.path,
      threshold: 27.0,
      min_scene_len: 1.0,
    });

    return {
      success: true,
      message: 'Reprocessing started',
    };
  }

  /**
   * 删除媒体
   */
  @Post('/delete')
  async delete(@Body() body: { id: number }) {
    await this.mediaService.delete(body.id);
    return {
      success: true,
      message: 'Media deleted',
    };
  }
}
