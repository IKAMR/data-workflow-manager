"""Compact native graphical counts; no changes to underlying table values."""
from PySide6.QtCore import Qt, QRect, QSize
from PySide6.QtGui import QColor, QPainter, QPixmap, QIcon, QPen
from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QStyle, QWidget, QToolButton
from app.extraction_dashboard_v031_a35 import PALETTE

BAR_ROLE=int(Qt.ItemDataRole.UserRole)+41

def mode_icon(mode, foreground, accent):
    pix=QPixmap(36,26);pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(foreground,1.4))
    p.drawRoundedRect(QRect(1,1,33,23),2,2)
    if mode=='auto':
        p.drawText(QRect(1,1,33,23),Qt.AlignmentFlag.AlignCenter,'A')
    elif mode in ('chart','vertical'):
        for i,h in enumerate((7,15,11,18)):
            p.fillRect(5+i*7,22-h,5,h,accent)
    else:
        for i,w in enumerate((12,23,17)):
            y=6+i*6
            if mode=='table':p.drawLine(5,y,30,y);p.drawLine(18,y-2,18,y+2)
            else:
                if mode=='combined':p.drawLine(4,y,10,y)
                start=12 if mode=='combined' else 5
                p.fillRect(start,y-1,min(w,20 if mode=='combined' else 25),4,accent)
    p.end();return QIcon(pix)

def mode_buttons(parent, layout, callback, scope):
    buttons={}
    for mode,label in [('table','Tabell'),('chart','Diagram'),('combined','Kombinert')]:
        b=QToolButton(parent);b.setCheckable(True);b.setIconSize(QSize(36,26));b.setFixedSize(42,32)
        b.setToolTip(scope+' – '+label);b.setAccessibleName(scope+' – '+label)
        b.setStyleSheet('QToolButton { padding: 0px; } QToolButton:checked { border: 1px solid #79caa1; }')
        b.setIcon(mode_icon(mode,b.palette().buttonText().color(),QColor('#79caa1')))
        b.clicked.connect(lambda checked=False,k=mode:callback(k))
        layout.addWidget(b);buttons[mode]=b
    return buttons

class BarDelegate(QStyledItemDelegate):
    """Keep number visible, preserve sorting/selection, scale per measured group."""
    def __init__(self,parent):
        super().__init__(parent);self.enabled=False

    def paint(self,painter,option,index):
        bar=index.data(BAR_ROLE)
        if not self.enabled or not isinstance(bar,(tuple,list)) or len(bar)!=3:
            super().paint(painter,option,index);return
        n,maximum,color=bar
        if type(n) is not int or not isinstance(maximum,int) or n<0:
            super().paint(painter,option,index);return
        opt=QStyleOptionViewItem(option);self.initStyleOption(opt,index)
        opt.text=''
        style=opt.widget.style() if opt.widget else self.parent().style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem,opt,painter,opt.widget)
        painter.save()
        rect=option.rect.adjusted(4,5,-5,-5)
        text=f'{n:,}'.replace(',',' ')
        width=option.fontMetrics.horizontalAdvance(text)+10
        plot=max(0,rect.width()-width)
        if maximum and plot and n:
            fill=round(plot*n/maximum)
            painter.fillRect(QRect(rect.x(),rect.y(),max(1,min(plot,fill)),max(1,rect.height())),QColor(color))
        selected=bool(option.state & QStyle.StateFlag.State_Selected)
        painter.setPen(option.palette.highlightedText().color() if selected else option.palette.text().color())
        painter.drawText(rect,Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,text)
        painter.restore()

class PuidStrip(QWidget):
    """Single stacked bar, one first-selected PUID per file, with exact legend."""
    def __init__(self,parent=None):
        super().__init__(parent);self.segments=[]
        self.setMinimumHeight(24);self.setMaximumHeight(30)
    def set_segments(self,segments):
        self.segments=list(segments)
        self.setToolTip('\n'.join(f'{k}: {n:,}'.replace(',',' ') for k,n in segments))
        self.update()
    def paintEvent(self,event):
        if not self.segments:return
        p=QPainter(self)
        total=sum(n for _,n in self.segments)
        if total:
            x=0;offset=0
            for i,(label,n) in enumerate(self.segments):
                offset+=n;end=round(self.width()*offset/total)
                p.fillRect(QRect(x,3,end-x,max(1,self.height()-6)),QColor(PALETTE[i%len(PALETTE)]))
                if end-x>p.fontMetrics().horizontalAdvance(label)+12:
                    p.setPen(QColor('#13251d'));p.drawText(QRect(x,3,end-x,self.height()-6),Qt.AlignmentFlag.AlignCenter,label)
                x=end
        p.end()


from PySide6.QtCore import QEvent, Signal
from PySide6.QtWidgets import QAbstractScrollArea, QFrame, QToolTip
from app.extraction_dashboard_v031_a35 import chart_orientation, ORIENTATIONS
from app.extraction_review_v031_a36 import compact_widths, column_width, short_label, short_number


def orientation_button(parent, layout, callback, scope):
    b=QToolButton(parent);b.setFixedSize(40,32);b.setIconSize(QSize(32,24))
    b.setStyleSheet('QToolButton { padding: 0px; }')
    b.clicked.connect(lambda _:callback())
    layout.addWidget(b)
    set_orientation_icon(b,'auto',scope)
    return b


def set_orientation_icon(button, preference, scope):
    label={'auto':'Automatisk','vertical':'Vertikale søyler','horizontal':'Horisontale stolper'}[preference]
    button.setIcon(mode_icon(preference,button.palette().buttonText().color(),QColor('#79caa1')))
    button.setToolTip(scope+' – '+label+' (klikk for å bytte: auto / vertikal / horisontal)')
    button.setAccessibleName(scope+' – '+label)


def number_text(segments):
    values=[n for _,n,_ in segments if type(n) is int and n>=0]
    if not values:
        return str(segments[0][1]) if segments and segments[0][1] is not None else 'Ukjent'
    return ('≥ ' if len(values)!=len(segments) else '')+f'{sum(values):,}'.replace(',',' ')


class AdaptiveBarChart(QAbstractScrollArea):
    """Real independent charts with scrollable categories and readable axes."""
    activated=Signal(object)
    chosen=Signal(object)

    def __init__(self,parent=None):
        super().__init__(parent)
        self.groups=[];self.preference='auto';self.orientation='vertical';self.selection=None
        self._hits=[];self._blocks=[];self._header_hits=[]
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumSize(260,175)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.horizontalScrollBar().setAccessibleName('Rull diagramkategorier')
        self.verticalScrollBar().setAccessibleName('Rull diagramkategorier')

    def sizeHint(self):
        return QSize(440,210)

    def set_groups(self,groups,selection=None):
        self.groups=groups;self.selection=selection;self._reflow()

    def set_preference(self,preference):
        self.preference=preference;self._reflow()

    def _reflow(self):
        if not hasattr(self,'groups'):return
        w=max(1,self.viewport().width());h=max(1,self.viewport().height())
        direction=chart_orientation(self.width(),self.height(),self.preference)
        if direction!=self.orientation:
            self.horizontalScrollBar().setValue(0);self.verticalScrollBar().setValue(0)
        self.orientation=direction
        fm=self.fontMetrics();rh=max(24,fm.height()+9);head=fm.height()*2+12
        self._blocks=[]
        if direction=='vertical':
            widths=compact_widths([len(bars) for _,bars in self.groups],w,fm.height())
            x=0
            for width,(title,bars) in zip(widths,self.groups):
                self._blocks.append((QRect(x,0,width,h),title,bars));x+=width
            self.verticalScrollBar().setRange(0,0)
            self.horizontalScrollBar().setPageStep(w)
            self.horizontalScrollBar().setRange(0,max(0,x-w))
        else:
            y=0
            for title,bars in self.groups:
                height=head+len(bars)*rh+8
                self._blocks.append((QRect(0,y,w,height),title,bars));y+=height
            self.horizontalScrollBar().setRange(0,0)
            self.verticalScrollBar().setPageStep(h)
            self.verticalScrollBar().setSingleStep(rh)
            self.verticalScrollBar().setRange(0,max(0,y-h))
        self.viewport().update()

    def resizeEvent(self,event):
        super().resizeEvent(event);self._reflow()

    def scrollContentsBy(self,dx,dy):
        self.viewport().update()

    def paintEvent(self,event):
        p=QPainter(self.viewport());p.fillRect(self.viewport().rect(),self.palette().base());p.setPen(self.palette().text().color())
        fm=p.fontMetrics();lh=fm.height();head=lh*2+12
        self._hits=[];self._header_hits=[]
        if not self.groups:
            p.drawText(self.viewport().rect(),Qt.AlignmentFlag.AlignCenter,'Ingen lagrede målinger');p.end();return
        dx=self.horizontalScrollBar().value();dy=self.verticalScrollBar().value()
        fg=self.palette().text().color();muted=self.palette().mid().color()
        for raw,title,bars in self._blocks:
            r=raw.translated(-dx,-dy)
            if not r.intersects(self.viewport().rect()):continue
            maximum=max((sum(n for _,n,_ in seg if type(n) is int and n>=0) for _,seg,_ in bars),default=0)
            p.setPen(fg)
            has_numbers=any(type(n) is int for _,seg,_ in bars for _,n,_ in seg)
            scale=('Maks: '+f'{maximum:,}'.replace(',',' ')) if has_numbers else 'Ingen tallverdi'
            p.drawText(QRect(r.x()+4,r.y()+2,max(1,r.width()-8),lh),Qt.AlignmentFlag.AlignLeft,
                       fm.elidedText(title,Qt.TextElideMode.ElideRight,max(1,r.width()-8)))
            p.drawText(QRect(r.x()+4,r.y()+lh+3,max(1,r.width()-8),lh),Qt.AlignmentFlag.AlignLeft,
                       fm.elidedText(scale,Qt.TextElideMode.ElideRight,max(1,r.width()-8)))
            self._header_hits.append((QRect(r.x(),r.y(),r.width(),lh*2+5),title+'\n'+scale))
            if self.orientation=='vertical':
                bw=(r.width()-12)/max(1,len(bars))
                top=r.y()+lh*3+8
                # Prefer a horizontal abbreviation, rotate only when there is room
                # for both usable labels and a meaningful plot.
                rotated=any(fm.horizontalAdvance(short_label(label))>bw-4 for label,_,_ in bars) and r.height()>=lh*12
                label_space=min(86,max(lh*3,r.height()//3)) if rotated else lh*2+5
                bottom=max(top+1,r.bottom()-label_space)
                p.setPen(muted);p.drawLine(r.x()+6,bottom,r.right()-6,bottom)
                for i,(label,segments,key) in enumerate(bars):
                    x=r.x()+6+int(i*bw);cell=QRect(x,top-lh,int(bw),max(1,r.bottom()-top+lh))
                    if not cell.intersects(self.viewport().rect()):continue
                    barw=column_width(bw,lh);bx=x+(int(bw)-barw)//2
                    total=0;prev=bottom
                    for _,n,color in segments:
                        if type(n) is not int or n<0:continue
                        total+=n;end=bottom-round((bottom-top)*total/max(1,maximum))
                        if prev>end:p.fillRect(bx,end,barw,prev-end,QColor(color))
                        prev=end
                    p.setPen(fg)
                    exact=number_text(segments);available=max(1,int(bw)-2)
                    display=exact if fm.horizontalAdvance(exact)<=available else short_number(exact)
                    p.drawText(QRect(x,max(top-lh,prev-lh-2),int(bw),lh),
                         Qt.AlignmentFlag.AlignCenter,fm.elidedText(display,Qt.TextElideMode.ElideRight,available))
                    caption=label if fm.horizontalAdvance(label)<=bw-4 else short_label(label)
                    if rotated and fm.horizontalAdvance(caption)>bw-4:
                        p.save();p.translate(x+int(bw)//2,bottom+3);p.rotate(90)
                        p.drawText(QRect(0,-lh//2,label_space-5,lh),Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter,
                                   fm.elidedText(caption,Qt.TextElideMode.ElideRight,label_space-7))
                        p.restore()
                    else:
                        p.drawText(QRect(x,bottom+3,int(bw),lh),Qt.AlignmentFlag.AlignCenter,
                            fm.elidedText(caption,Qt.TextElideMode.ElideRight,max(1,int(bw)-4)))
                    self._hit(p,cell,label,segments,key,title)
            else:
                rh=max(24,lh+9);labelw=max(55,min(r.width()//2,220));numw=max(58,fm.horizontalAdvance('≥ 000 000 000')+8)
                plot=max(1,r.width()-labelw-numw-18)
                for i,(label,segments,key) in enumerate(bars):
                    y=r.y()+head+i*rh;cell=QRect(r.x()+3,y,r.width()-6,rh)
                    if not cell.intersects(self.viewport().rect()):continue
                    p.setPen(fg);p.drawText(QRect(r.x()+6,y,labelw-5,rh),Qt.AlignmentFlag.AlignVCenter,
                         fm.elidedText(label,Qt.TextElideMode.ElideRight,labelw-5))
                    start=r.x()+labelw+6;total=0;prev=start
                    for _,n,color in segments:
                        if type(n) is not int or n<0:continue
                        total+=n;end=start+round(plot*total/max(1,maximum))
                        if end>prev:p.fillRect(prev,y+4,end-prev,rh-8,QColor(color))
                        prev=end
                    p.setPen(fg);p.drawText(QRect(start+plot+4,y,numw,rh),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight,
                        fm.elidedText(number_text(segments),Qt.TextElideMode.ElideRight,numw))
                    self._hit(p,cell,label,segments,key,title)
        p.end()

    def _hit(self,p,rect,label,segments,key,title):
        self._hits.append((rect,label,segments,key,title))
        if key is not None and key==self.selection:
            p.setPen(QPen(QColor('#79caa1'),1));p.drawRect(rect.adjusted(0,0,-1,-1))

    def _at(self,pos):
        return next((hit for hit in self._hits if hit[0].contains(pos)),None)

    def viewportEvent(self,event):
        if event.type()==QEvent.Type.ToolTip:
            hit=self._at(event.pos())
            if hit:
                _,label,segments,_,title=hit
                QToolTip.showText(event.globalPos(),title+'\n'+label+'\n'+'\n'.join(
                    f'{name}: {number_text(((name,n,color),))}' for name,n,color in segments),self.viewport())
                return True
            for rect,label in self._header_hits:
                if rect.contains(event.pos()):
                    QToolTip.showText(event.globalPos(),label,self.viewport());return True
        return super().viewportEvent(event)

    def mousePressEvent(self,event):
        hit=self._at(event.position().toPoint())
        if hit and hit[3] is not None:self.chosen.emit(hit[3])
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self,event):
        hit=self._at(event.position().toPoint())
        if hit and hit[3] is not None:self.activated.emit(hit[3])
        super().mouseDoubleClickEvent(event)


from .result_center_v018_a13 import YearBarChart
from .annual_chart_layout_v031_a30 import YearPlot, format_count, scale_ticks

class ResponsiveYearChart(YearBarChart):
    def __init__(self,parent=None):
        self.preference='auto';self._requested=None
        super().__init__(parent,compact=True)

    def set_preference(self,preference):
        self.preference=preference;self._orient()

    def set_data(self,data,metrics,*,stacked=False,horizontal=False):
        self._requested=(data,metrics,stacked)
        self._orient(force=True)

    def _orient(self,force=False):
        if self._requested is None:return
        horizontal=chart_orientation(self.width(),self.height(),self.preference)=='horizontal'
        if force or horizontal!=self.horizontal:
            data,metrics,stacked=self._requested
            super().set_data(data,metrics,stacked=stacked,horizontal=horizontal)
            if horizontal and not stacked:
                self.stacked=False
                self._maximum=max(1,max((row[k] for row in data.rows for k in metrics if row.get(k) is not None),default=0))
                self._update_layout()

    def resizeEvent(self,event):
        super().resizeEvent(event);self._orient()


    def _horizontal_plot(self):
        plot=super()._horizontal_plot()
        if self.stacked:return plot
        return YearPlot(plot.left,plot.right,max(plot.group_width,12*len(self._metrics())+6),len(self._year_keys))

    def _paint_horizontal(self,painter,metrics,text):
        if self.stacked:
            return super()._paint_horizontal(painter,metrics,text)
        view=self.viewport();fm=painter.fontMetrics();plot=self._horizontal_plot()
        left=max(50,fm.horizontalAdvance('0000')+15);width=max(0,view.width()-16-left)
        if not plot.width or not width:return
        for tick in scale_ticks(self._maximum):
            x=left+round(width*tick/self._maximum)
            painter.setPen(self.palette().mid().color());painter.drawLine(x,plot.left,x,plot.right)
            painter.setPen(text);label=format_count(tick);w=fm.horizontalAdvance(label)+4
            painter.drawText(QRect(max(0,min(view.width()-w,x-w//2)),plot.right+4,w,fm.height()),Qt.AlignmentFlag.AlignCenter,label)
        offset=self.verticalScrollBar().value()
        painter.save();painter.setClipRect(QRect(0,plot.left,view.width(),plot.width))
        for index in plot.visible_indices(offset):
            row=self.data.rows[index];y=plot.x(index,offset)
            painter.setPen(text)
            painter.drawText(QRect(3,y,left-9,plot.group_width),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight,str(row['year']))
            h=max(3,(plot.group_width-6)//max(1,len(metrics)))
            for j,(key,_,color) in enumerate(metrics):
                n=row.get(key)
                if n is not None and n>0:painter.fillRect(left,y+3+j*h,max(1,round(width*n/self._maximum)),h-2,color)
        painter.restore()
