import { Provide, Inject } from '@midwayjs/core';
import { InjectEntityModel } from '@midwayjs/typeorm';
import { Repository } from 'typeorm';
import { Media, MediaStatus } from '../entity/media.entity';

@Provide()
export class MediaService {
  @InjectEntityModel(Media)
  mediaRepository: Repository<Media>;

  /**
   * 创建媒体记录
   */
  async create(data: Partial<Media>): Promise<Media> {
    const media = this.mediaRepository.create(data);
    return await this.mediaRepository.save(media);
  }

  /**
   * 根据 ID 查询媒体
   */
  async findById(id: number): Promise<Media> {
    return await this.mediaRepository.findOne({ where: { id } });
  }

  /**
   * 查询所有媒体（分页）
   */
  async findAll(page = 1, pageSize = 20): Promise<{ list: Media[]; total: number }> {
    const [list, total] = await this.mediaRepository.findAndCount({
      skip: (page - 1) * pageSize,
      take: pageSize,
      order: { createdAt: 'DESC' },
    });
    return { list, total };
  }

  /**
   * 更新媒体状态
   */
  async updateStatus(id: number, status: MediaStatus): Promise<void> {
    await this.mediaRepository.update({ id }, { status });
  }

  /**
   * 根据状态查询媒体
   */
  async findByStatus(status: MediaStatus): Promise<Media[]> {
    return await this.mediaRepository.find({ where: { status } });
  }

  /**
   * 删除媒体
   */
  async delete(id: number): Promise<void> {
    await this.mediaRepository.delete({ id });
  }
}
