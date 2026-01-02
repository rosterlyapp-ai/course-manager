"""
Excel export utilities for Course Manager.
"""

from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def create_styled_workbook():
    """Create a workbook with common styles."""
    wb = Workbook()
    return wb


def style_header_row(ws, num_columns):
    """Apply styling to header row."""
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    for col in range(1, num_columns + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border


def auto_adjust_columns(ws):
    """Auto-adjust column widths based on content."""
    for column_cells in ws.columns:
        length = max(len(str(cell.value or '')) for cell in column_cells)
        adjusted_width = min(length + 2, 50)
        ws.column_dimensions[get_column_letter(column_cells[0].column)].width = adjusted_width


def export_people_to_excel(course, person_type=None):
    """Export participants or faculty to Excel with all their responses."""
    wb = create_styled_workbook()
    ws = wb.active

    if person_type == 'faculty':
        ws.title = 'Faculty'
        people = course.get_faculty()
    elif person_type == 'participant':
        ws.title = 'Participants'
        people = course.get_participants()
    else:
        ws.title = 'All People'
        people = course.people.all()

    questions = course.questions.filter(is_active=True).order_by('order')

    headers = [
        'Last Name',
        'First Name',
        'Email',
        'Type',
        'Status',
        'Hotel Status',
        'Hotel Nights',
    ]
    headers.extend([q.text for q in questions])

    for col, header in enumerate(headers, start=1):
        ws.cell(row=1, column=col, value=header)

    style_header_row(ws, len(headers))

    for row_num, person in enumerate(people, start=2):
        responses = person.get_responses_dict()

        ws.cell(row=row_num, column=1, value=person.last_name)
        ws.cell(row=row_num, column=2, value=person.first_name)
        ws.cell(row=row_num, column=3, value=person.email)
        ws.cell(row=row_num, column=4, value=person.get_person_type_display())
        ws.cell(row=row_num, column=5, value=person.get_status_display())
        ws.cell(row=row_num, column=6, value=person.get_hotel_status_display())
        ws.cell(row=row_num, column=7, value=', '.join(person.hotel_nights_requested))

        for col_offset, question in enumerate(questions):
            answer = responses.get(question.id, '')
            ws.cell(row=row_num, column=8 + col_offset, value=answer)

    auto_adjust_columns(ws)

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def export_hotel_summary_to_excel(course):
    """Export hotel room summary to Excel."""
    wb = create_styled_workbook()

    ws1 = wb.active
    ws1.title = 'Rooms Per Night'

    headers = ['Night', 'Participants', 'Faculty', 'Total']
    for col, header in enumerate(headers, start=1):
        ws1.cell(row=1, column=col, value=header)
    style_header_row(ws1, len(headers))

    hotel_nights = sorted(course.hotel_nights)

    for row_num, night in enumerate(hotel_nights, start=2):
        participant_count = course.get_participants().filter(
            status='confirmed',
            hotel_nights_requested__contains=[night]
        ).count()

        faculty_count = course.get_faculty().filter(
            status='confirmed',
            hotel_nights_requested__contains=[night]
        ).count()

        ws1.cell(row=row_num, column=1, value=night)
        ws1.cell(row=row_num, column=2, value=participant_count)
        ws1.cell(row=row_num, column=3, value=faculty_count)
        ws1.cell(row=row_num, column=4, value=participant_count + faculty_count)

    auto_adjust_columns(ws1)

    ws2 = wb.create_sheet('Stay Sequences')

    headers = ['Sequence', 'Participants', 'Faculty', 'Total']
    for col, header in enumerate(headers, start=1):
        ws2.cell(row=1, column=col, value=header)
    style_header_row(ws2, len(headers))

    sequences = get_hotel_sequences(hotel_nights)
    confirmed_people = course.people.filter(status='confirmed')

    row_num = 2
    for seq_name, seq_nights in sequences:
        participant_count = 0
        faculty_count = 0

        for person in confirmed_people:
            person_nights = set(person.hotel_nights_requested)
            seq_set = set(seq_nights)

            if person_nights == seq_set:
                if person.person_type == 'participant':
                    participant_count += 1
                else:
                    faculty_count += 1

        ws2.cell(row=row_num, column=1, value=seq_name)
        ws2.cell(row=row_num, column=2, value=participant_count)
        ws2.cell(row=row_num, column=3, value=faculty_count)
        ws2.cell(row=row_num, column=4, value=participant_count + faculty_count)
        row_num += 1

    auto_adjust_columns(ws2)

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def get_hotel_sequences(hotel_nights):
    """Generate all possible contiguous sequences of hotel nights."""
    if not hotel_nights:
        return []

    sorted_nights = sorted(hotel_nights)
    sequences = []
    n = len(sorted_nights)

    for start in range(n):
        for end in range(start, n):
            seq_nights = sorted_nights[start:end + 1]

            if len(seq_nights) == 1:
                seq_name = f"Night {start + 1} only ({seq_nights[0]})"
            elif len(seq_nights) == n:
                seq_name = f"All nights ({seq_nights[0]} to {seq_nights[-1]})"
            else:
                seq_name = f"Nights {start + 1}-{end + 1} ({seq_nights[0]} to {seq_nights[-1]})"

            sequences.append((seq_name, seq_nights))

    return sequences
