import { Entity, Column, PrimaryGeneratedColumn, ManyToOne, JoinColumn } from 'typeorm';
import { Media } from './media.entity';

@Entity('scene')
export class Scene {
  @PrimaryGeneratedColumn('increment', { type: 'bigint' })
  id: number;

  @Column({ name: 'media_id', type: 'bigint' })
  mediaId: number;

  @ManyToOne(() => Media)
  @JoinColumn({ name: 'media_id' })
  media: Media;

  @Column({ name: 'start_time', type: 'float' })
  startTime: number;

  @Column({ name: 'end_time', type: 'float' })
  endTime: number;

  @Column({ name: 'keyframe_path', type: 'varchar', length: 512, nullable: true })
  keyframePath: string;
}
